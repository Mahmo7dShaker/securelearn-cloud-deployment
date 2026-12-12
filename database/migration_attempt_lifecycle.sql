-- Phase 2 audit: attempt lifecycle, replay protection and anonymous result privacy.
--
-- Additive and idempotent. Existing attempts keep their rows; they simply have no token,
-- which means they can still be opened by their owner or an administrator.

ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS attempt_token VARCHAR(64);
ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS access_token VARCHAR(64);
ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS status VARCHAR(20) NOT NULL DEFAULT 'submitted';

-- Plain unique indexes: PostgreSQL treats NULLs as distinct, so legacy rows are fine and
-- ON CONFLICT (attempt_token) can infer the index.
CREATE UNIQUE INDEX IF NOT EXISTS idx_quiz_results_attempt_token
    ON quiz_results(attempt_token);
CREATE UNIQUE INDEX IF NOT EXISTS idx_quiz_results_access_token
    ON quiz_results(access_token);
CREATE INDEX IF NOT EXISTS idx_quiz_results_status ON quiz_results(status);
