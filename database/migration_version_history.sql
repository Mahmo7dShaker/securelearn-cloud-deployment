-- Increment L: version history for questions.
--
-- Additive and idempotent. Each edit stores the previous state of the row, so a mistake can
-- be inspected and rolled back. History is append-only.

CREATE TABLE IF NOT EXISTS question_versions (
    id SERIAL PRIMARY KEY,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    username VARCHAR(40),
    snapshot JSONB NOT NULL,
    note VARCHAR(200) NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_question_versions_question
    ON question_versions(question_id, version DESC);
