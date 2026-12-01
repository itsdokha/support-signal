import json
import logging
from uuid import UUID, uuid4

import pika
import psycopg
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from psycopg.rows import dict_row

from app.config import AMQP_URL, DATABASE_URL, QUEUE_NAME
from app.model import train

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger(__name__)
app = FastAPI(title='Support Signal API', version='1.0.0', description='Асинхронная классификация обращений поддержки')


class TicketIn(BaseModel):
    text: str = Field(min_length=10, max_length=2000)


def db():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


@app.get('/health')
def health():
    try:
        with db() as conn:
            conn.execute('SELECT 1')
        return {'status': 'ok'}
    except psycopg.Error as exc:
        raise HTTPException(503, 'Database unavailable') from exc


@app.post('/tickets', status_code=202)
def create_ticket(ticket: TicketIn):
    ticket_id = uuid4()
    with db() as conn:
        conn.execute('INSERT INTO predictions (id, text, status) VALUES (%s, %s, %s)',
                     (ticket_id, ticket.text.strip(), 'queued'))
    try:
        connection = pika.BlockingConnection(pika.URLParameters(AMQP_URL))
        try:
            channel = connection.channel()
            channel.queue_declare(queue=QUEUE_NAME, durable=True)
            channel.confirm_delivery()
            channel.basic_publish(
                exchange='', routing_key=QUEUE_NAME,
                body=json.dumps({'id': str(ticket_id)}).encode('utf-8'),
                properties=pika.BasicProperties(delivery_mode=2, content_type='application/json'),
                mandatory=True,
            )
        finally:
            connection.close()
    except Exception as exc:
        logger.exception('Could not enqueue ticket %s', ticket_id)
        with db() as conn:
            conn.execute("UPDATE predictions SET status='failed', error=%s WHERE id=%s",
                         ('Message broker unavailable', ticket_id))
        raise HTTPException(503, 'Message broker unavailable') from exc
    logger.info('Ticket queued id=%s', ticket_id)
    return {'id': ticket_id, 'status': 'queued'}


@app.get('/tickets/{ticket_id}')
def get_ticket(ticket_id: UUID):
    with db() as conn:
        row = conn.execute('SELECT * FROM predictions WHERE id=%s', (ticket_id,)).fetchone()
    if row is None:
        raise HTTPException(404, 'Ticket not found')
    return row


@app.get('/tickets')
def list_tickets(limit: int = Query(100, ge=1, le=500),
                 priority: str | None = Query(None, pattern='^(high|normal)$'),
                 category: str | None = Query(None, pattern='^(access|billing|delivery|product)$')):
    clauses = []
    params = []
    if priority:
        clauses.append('priority=%s')
        params.append(priority)
    if category:
        clauses.append('category=%s')
        params.append(category)
    where = 'WHERE ' + ' AND '.join(clauses) if clauses else ''
    with db() as conn:
        return conn.execute(f'SELECT * FROM predictions {where} ORDER BY created_at DESC LIMIT %s',
                            (*params, limit)).fetchall()


@app.get('/metrics/summary')
def summary():
    with db() as conn:
        totals = conn.execute('''
            SELECT COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE status='done') AS processed,
                   COUNT(*) FILTER (WHERE status='queued') AS queued,
                   COUNT(*) FILTER (WHERE priority='high') AS urgent,
                   ROUND(AVG(latency_ms)::numeric, 1) AS avg_latency_ms
            FROM predictions
        ''').fetchone()
        by_category = conn.execute('''
            SELECT category, COUNT(*) AS count FROM predictions
            WHERE status='done' GROUP BY category ORDER BY count DESC
        ''').fetchall()
    return {**totals, 'by_category': by_category}


@app.get('/metrics/daily')
def daily_metrics():
    with db() as conn:
        return conn.execute('SELECT * FROM daily_metrics ORDER BY day DESC, category, priority LIMIT 200').fetchall()


@app.post('/model/retrain')
def retrain():
    result = train()
    logger.info('Model retrained with %s rows', result['samples'])
    return {'status': 'updated', **result}
