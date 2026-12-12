-- ============================================================================
-- SecureLearn: Dynamic Quiz Management Platform migration
-- ----------------------------------------------------------------------------
-- Apply this to an existing database before starting the new application code:
--
--   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_dynamic_quiz.sql
--
-- Every statement is additive and idempotent, so the file can be run again.
-- It adds:
--   * categories.is_active             - enable/disable a quiz category
--   * awareness_modules.is_active      - enable/disable an academy module
--   * app_settings                     - quiz settings (questions per quiz)
-- Existing categories, questions, awareness modules, quiz_results and
-- result_answers rows are left exactly as they are. New columns default to
-- TRUE, so the current content stays visible after the migration.
--
-- The same statements are appended to database/schema.sql, so a fresh install
-- created from schema.sql + seed.sql already includes them.
-- ============================================================================

-- Dynamic Quiz Management Platform (Stage 3). Additive and safe to re-run.
-- No existing row is deleted or rewritten and no historical result snapshot changes.
CREATE TABLE IF NOT EXISTS awareness_modules (
    id INTEGER PRIMARY KEY,
    title VARCHAR(180) NOT NULL,
    category VARCHAR(80) NOT NULL,
    summary TEXT NOT NULL,
    content_json JSONB NOT NULL
);

ALTER TABLE categories ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE awareness_modules ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;

CREATE TABLE IF NOT EXISTS app_settings (
    key VARCHAR(60) PRIMARY KEY,
    value JSONB NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO app_settings (key, value) VALUES ('quiz_questions_per_quiz', '10'::jsonb)
ON CONFLICT (key) DO NOTHING;

CREATE INDEX IF NOT EXISTS idx_categories_active ON categories(is_active);
CREATE INDEX IF NOT EXISTS idx_awareness_modules_active ON awareness_modules(is_active);
