import os

import psycopg
from dagster import DefaultScheduleStatus, Definitions, ScheduleDefinition, job, op


@op
def refresh_daily_metrics():
    with psycopg.connect(os.environ['DATABASE_URL']) as conn:
        # Rebuild the small aggregate so late or corrected results are included.
        conn.execute('TRUNCATE daily_metrics')
        conn.execute('''
            INSERT INTO daily_metrics (day, category, priority, ticket_count, avg_latency_ms)
            SELECT (created_at AT TIME ZONE 'UTC')::date, category, priority,
                   COUNT(*), AVG(latency_ms)
            FROM predictions
            WHERE status='done'
            GROUP BY 1, 2, 3
        ''')


@job
def daily_metrics_job():
    refresh_daily_metrics()


defs = Definitions(
    jobs=[daily_metrics_job],
    schedules=[ScheduleDefinition(job=daily_metrics_job, cron_schedule='* * * * *',
                                  execution_timezone='UTC', default_status=DefaultScheduleStatus.RUNNING)],
)
