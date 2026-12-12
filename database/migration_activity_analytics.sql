-- Increment I/J: activity log and analytics.
--
-- Additive and idempotent. The log is append-only and never changes content tables.

CREATE TABLE IF NOT EXISTS activity_log (
    id SERIAL PRIMARY KEY,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    username VARCHAR(40),
    action VARCHAR(40) NOT NULL,
    entity VARCHAR(30) NOT NULL,
    entity_id INTEGER,
    summary TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_activity_log_created ON activity_log(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_activity_log_entity ON activity_log(entity, entity_id);
