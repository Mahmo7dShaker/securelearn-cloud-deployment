-- SecureLearn Stage 1 schema. Additive and safe to re-run.
CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    slug VARCHAR(80) NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS questions (
    id SERIAL PRIMARY KEY,
    question_text TEXT NOT NULL,
    options JSONB NOT NULL,
    correct_option INTEGER NOT NULL,
    explanation TEXT NOT NULL
);

ALTER TABLE questions ADD COLUMN IF NOT EXISTS category_id INTEGER;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS question_type VARCHAR(20) NOT NULL DEFAULT 'mcq';
ALTER TABLE questions ADD COLUMN IF NOT EXISTS scenario_context TEXT;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'questions_category_id_fkey'
          AND conrelid = 'questions'::regclass
    ) THEN
        ALTER TABLE questions
            ADD CONSTRAINT questions_category_id_fkey
            FOREIGN KEY (category_id) REFERENCES categories(id);
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS quiz_results (
    id SERIAL PRIMARY KEY,
    participant_name VARCHAR(100) NOT NULL,
    score INTEGER NOT NULL,
    total_questions INTEGER NOT NULL,
    submitted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS correct_answers INTEGER;
ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS score_percent INTEGER;

-- Preserve pre-migration attempts, whose score column stored the raw correct count.
UPDATE quiz_results
SET correct_answers = COALESCE(correct_answers, score),
    score_percent = COALESCE(
        score_percent,
        CASE WHEN total_questions > 0
             THEN ROUND((COALESCE(correct_answers, score) * 100.0) / total_questions)::INTEGER
             ELSE 0 END
    )
WHERE correct_answers IS NULL OR score_percent IS NULL;

ALTER TABLE quiz_results ALTER COLUMN correct_answers SET NOT NULL;
ALTER TABLE quiz_results ALTER COLUMN score_percent SET NOT NULL;

CREATE TABLE IF NOT EXISTS result_answers (
    id SERIAL PRIMARY KEY,
    result_id INTEGER NOT NULL REFERENCES quiz_results(id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES questions(id),
    selected_option INTEGER NOT NULL,
    is_correct BOOLEAN NOT NULL
);

-- Immutable per-attempt content snapshot. Nullable for legacy rows; new submissions fill all fields.
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_question_text TEXT;
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_options JSONB;
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_correct_option INTEGER;
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_explanation TEXT;
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_question_type VARCHAR(20);
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_scenario_context TEXT;
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_category_name VARCHAR(80);

CREATE INDEX IF NOT EXISTS idx_questions_category_active
    ON questions(category_id, is_active);
CREATE INDEX IF NOT EXISTS idx_quiz_results_submitted
    ON quiz_results(submitted_at DESC);
CREATE INDEX IF NOT EXISTS idx_result_answers_result
    ON result_answers(result_id);

-- Security Awareness expansion. Additive migration; existing quiz attempts remain intact.
CREATE TABLE IF NOT EXISTS awareness_modules (
    id INTEGER PRIMARY KEY,
    title VARCHAR(180) NOT NULL,
    category VARCHAR(80) NOT NULL,
    summary TEXT NOT NULL,
    content_json JSONB NOT NULL
);

ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS awareness_level VARCHAR(40);
CREATE TABLE IF NOT EXISTS result_category_scores (
    id SERIAL PRIMARY KEY,
    result_id INTEGER NOT NULL REFERENCES quiz_results(id) ON DELETE CASCADE,
    category_name VARCHAR(80) NOT NULL,
    correct_answers INTEGER NOT NULL,
    total_questions INTEGER NOT NULL,
    score_percent INTEGER NOT NULL,
    UNIQUE(result_id, category_name)
);
CREATE INDEX IF NOT EXISTS idx_result_category_scores_result
    ON result_category_scores(result_id);
