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

-- Dynamic Quiz Management Platform (Stage 3). Additive and safe to re-run.
-- No existing row is deleted or rewritten and no historical result snapshot changes.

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

-- Additive and idempotent: nothing existing is deleted, retyped or rewritten.
-- Safe to run on a live database and safe to run twice.

CREATE TABLE IF NOT EXISTS quizzes (
    id SERIAL PRIMARY KEY,
    slug VARCHAR(80) NOT NULL UNIQUE,
    title VARCHAR(160) NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category_id INTEGER REFERENCES categories(id),
    difficulty VARCHAR(20) NOT NULL DEFAULT 'beginner',
    status VARCHAR(20) NOT NULL DEFAULT 'draft',
    questions_per_quiz INTEGER NOT NULL DEFAULT 10,
    random_selection BOOLEAN NOT NULL DEFAULT FALSE,
    shuffle_questions BOOLEAN NOT NULL DEFAULT FALSE,
    shuffle_answers BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS quiz_questions (
    quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES questions(id),
    position INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (quiz_id, question_id)
);

CREATE INDEX IF NOT EXISTS idx_quiz_questions_quiz ON quiz_questions(quiz_id, position);
CREATE INDEX IF NOT EXISTS idx_quizzes_status ON quizzes(status);

CREATE TABLE IF NOT EXISTS content_backups (
    id SERIAL PRIMARY KEY,
    label VARCHAR(120) NOT NULL DEFAULT '',
    reason VARCHAR(40) NOT NULL DEFAULT 'manual',
    payload JSONB NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_content_backups_created ON content_backups(created_at DESC);

-- Additive and idempotent. Existing questions keep their content; the new columns
-- default to values that leave today's behaviour unchanged (1 point, beginner).

ALTER TABLE questions ADD COLUMN IF NOT EXISTS difficulty VARCHAR(20) NOT NULL DEFAULT 'beginner';
ALTER TABLE questions ADD COLUMN IF NOT EXISTS points INTEGER NOT NULL DEFAULT 1;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS topic VARCHAR(80);

CREATE TABLE IF NOT EXISTS tags (
    id SERIAL PRIMARY KEY,
    name VARCHAR(40) NOT NULL UNIQUE,
    slug VARCHAR(40) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS question_tags (
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (question_id, tag_id)
);

CREATE INDEX IF NOT EXISTS idx_questions_difficulty ON questions(difficulty);
CREATE INDEX IF NOT EXISTS idx_question_tags_tag ON question_tags(tag_id);

-- Increment E: accounts, attempt ownership and public quizzes.
--
-- Additive and idempotent. Nothing is dropped or rewritten. Existing quizzes are marked
-- public so that every quiz link that worked before the migration keeps working without a
-- sign-in; new quizzes default to private and need a signed-in student.
--
-- The two seeded accounts are DEMO accounts. Their passwords are documented in
-- DELIVERY_REPORT.md and .env.example and must be changed after the first sign-in:
--   admin   / Admin-Demo-2026!
--   student / Student-Demo-2026!
-- Both hashes are werkzeug scrypt hashes; the plain passwords are never stored.

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(40) NOT NULL,
    display_name VARCHAR(100) NOT NULL DEFAULT '',
    password_hash TEXT NOT NULL,
    role VARCHAR(10) NOT NULL DEFAULT 'student' CHECK (role IN ('admin', 'student')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_login_at TIMESTAMP,
    password_changed_at TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_lower ON users (lower(username));
CREATE INDEX IF NOT EXISTS idx_users_role ON users (role);

ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id) ON DELETE SET NULL;
ALTER TABLE quiz_results ADD COLUMN IF NOT EXISTS quiz_id INTEGER REFERENCES quizzes(id) ON DELETE SET NULL;
CREATE INDEX IF NOT EXISTS idx_quiz_results_user ON quiz_results(user_id);

ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS is_public BOOLEAN NOT NULL DEFAULT FALSE;

-- Increment F: multi-answer questions.
ALTER TABLE questions ADD COLUMN IF NOT EXISTS correct_options INTEGER[];
UPDATE questions SET correct_options = ARRAY[correct_option] WHERE correct_options IS NULL;

ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS selected_options INTEGER[];
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_correct_options INTEGER[];

UPDATE result_answers SET selected_options = ARRAY[selected_option] WHERE selected_options IS NULL;
UPDATE result_answers SET snapshot_correct_options = ARRAY[snapshot_correct_option]
    WHERE snapshot_correct_options IS NULL AND snapshot_correct_option IS NOT NULL;

-- Increment G: text, matching and ordering questions.
ALTER TABLE questions ADD COLUMN IF NOT EXISTS accepted_answers TEXT[];
ALTER TABLE questions ADD COLUMN IF NOT EXISTS match_pairs JSONB;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS correct_order INTEGER[];

ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS answer_text TEXT;
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS answer_json JSONB;
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_accepted_answers TEXT[];
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_match_pairs JSONB;
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_correct_order INTEGER[];

-- Increment H: exam rules per quiz.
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

-- Increment I/J: activity log.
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

-- Increment K: question feedback and notifications.
CREATE TABLE IF NOT EXISTS question_feedback (
    id SERIAL PRIMARY KEY,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    attempt_id INTEGER REFERENCES quiz_results(id) ON DELETE SET NULL,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    message TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'resolved')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP,
    resolved_by INTEGER REFERENCES users(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_question_feedback_status ON question_feedback(status, created_at DESC);

CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    body TEXT NOT NULL,
    link VARCHAR(200),
    read_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id, read_at);

-- Increment L: question version history.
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

-- Increment M: per-quiz review policy and mode.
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

-- Phase 2 audit: attempt lifecycle.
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
