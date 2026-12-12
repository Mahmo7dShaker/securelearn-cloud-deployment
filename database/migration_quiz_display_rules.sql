-- Increment M: per-quiz review policy and mode (section 9 of the specification).
--
-- Additive and idempotent. The defaults keep every existing quiz exactly as it behaved:
-- practice mode, review allowed, correct answers and explanations shown, retakes allowed.

ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS mode VARCHAR(10) NOT NULL DEFAULT 'practice';
ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS allow_retakes BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS show_correct_answers BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS show_explanations BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS enable_review BOOLEAN NOT NULL DEFAULT TRUE;

ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS review_allowed BOOLEAN;
ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS review_correct BOOLEAN;
ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS review_explanations BOOLEAN;

UPDATE quiz_results SET review_allowed = COALESCE(review_allowed, TRUE),
    review_correct = COALESCE(review_correct, TRUE),
    review_explanations = COALESCE(review_explanations, TRUE);
