CREATE TABLE IF NOT EXISTS predictions (
    id UUID PRIMARY KEY,
    text TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('queued', 'done', 'failed')),
    category TEXT,
    priority TEXT,
    confidence DOUBLE PRECISION,
    latency_ms DOUBLE PRECISION,
    error TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    processed_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS predictions_created_idx ON predictions (created_at DESC);
CREATE TABLE IF NOT EXISTS daily_metrics (
    day DATE NOT NULL,
    category TEXT NOT NULL,
    priority TEXT NOT NULL,
    ticket_count INTEGER NOT NULL,
    avg_latency_ms DOUBLE PRECISION NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (day, category, priority)
);
