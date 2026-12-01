import json
import logging
import time
from uuid import UUID

import pika
import psycopg

from app.config import AMQP_URL, DATABASE_URL, QUEUE_NAME
from app.model import Predictor

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger(__name__)


def run():
    predictor = Predictor()
    connection = pika.BlockingConnection(pika.URLParameters(AMQP_URL))
    channel = connection.channel()
    channel.queue_declare(queue=QUEUE_NAME, durable=True)
    channel.basic_qos(prefetch_count=1)

    def consume(ch, method, properties, body):
        ticket_id = UUID(json.loads(body)['id'])
        started = time.monotonic()
        try:
            with psycopg.connect(DATABASE_URL) as conn:
                row = conn.execute('SELECT text, status FROM predictions WHERE id=%s',
                                   (ticket_id,)).fetchone()
                if row is None or row[1] == 'done':
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                    return
                result = predictor.predict(row[0])
                latency = (time.monotonic() - started) * 1000
                conn.execute('''
                    UPDATE predictions SET category=%s, priority=%s, confidence=%s,
                    latency_ms=%s, status='done', error=NULL, processed_at=now()
                    WHERE id=%s
                ''', (result['category'], result['priority'], result['confidence'],
                      latency, ticket_id))
            logger.info('Ticket processed id=%s category=%s priority=%s latency_ms=%.1f',
                        ticket_id, result['category'], result['priority'], latency)
            ch.basic_ack(delivery_tag=method.delivery_tag)
        except Exception:
            logger.exception('Ticket processing failed id=%s', ticket_id)
            try:
                with psycopg.connect(DATABASE_URL) as conn:
                    conn.execute("UPDATE predictions SET status='failed', error=%s WHERE id=%s",
                                 ('Inference failed; see worker logs', ticket_id))
                ch.basic_ack(delivery_tag=method.delivery_tag)
            except psycopg.Error:
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

    channel.basic_consume(queue=QUEUE_NAME, on_message_callback=consume)
    logger.info('Worker listening on %s', QUEUE_NAME)
    channel.start_consuming()


if __name__ == '__main__':
    run()
