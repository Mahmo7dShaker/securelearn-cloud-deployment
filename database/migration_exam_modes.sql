-- Increment H: exam rules on a quiz (time limit, passing score, attempt limit, availability).
--
-- Additive and idempotent. Every column is nullable, so an existing quiz keeps behaving
-- exactly as it did: no limit, no pass mark, no window.

ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS time_limit_minutes INTEGER;
ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS passing_score INTEGER;
ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS max_attempts INTEGER;
ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS available_from TIMESTAMP;
ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS available_until TIMESTAMP;

ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS passed BOOLEAN;
ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS passing_score INTEGER;
ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS started_at TIMESTAMP;
ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS duration_seconds INTEGER;

CREATE INDEX IF NOT EXISTS idx_quiz_results_quiz_user ON quiz_results(quiz_id, user_id);
