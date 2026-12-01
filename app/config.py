import os

DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://support:support_local@localhost:5432/support_signal')
AMQP_URL = os.getenv('AMQP_URL', 'amqp://support:support_local@localhost:5672/%2F')
MODEL_PATH = os.getenv('MODEL_PATH', '/models/support_model.joblib')
QUEUE_NAME = 'support_tickets'
