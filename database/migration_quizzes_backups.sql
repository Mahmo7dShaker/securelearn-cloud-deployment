-- Increment A + B: quizzes as first-class objects, quiz question assignment,
-- and content backups.
--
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

-- Every category that already has active questions becomes one published quiz with the
-- same slug, so the student interface shows exactly the topics it shows today.
-- No is_public here: that column arrives in migration_users.sql, and this file must run
-- before it. The later migration marks every existing quiz public.
INSERT INTO quizzes (slug, title, description, category_id, status, questions_per_quiz)
SELECT c.slug, c.name, c.description, c.id, 'published', 10
FROM categories c
WHERE EXISTS (SELECT 1 FROM questions q WHERE q.category_id = c.id AND q.is_active = TRUE)
ON CONFLICT (slug) DO NOTHING;

-- Give those migrated quizzes their questions, but never touch a quiz that already has
-- some: an administrator may have curated it.
INSERT INTO quiz_questions (quiz_id, question_id, position)
SELECT z.id, q.id, (ROW_NUMBER() OVER (PARTITION BY z.id ORDER BY q.id) - 1)
FROM quizzes z
JOIN categories c ON c.id = z.category_id AND c.slug = z.slug
JOIN questions q ON q.category_id = c.id AND q.is_active = TRUE
WHERE NOT EXISTS (SELECT 1 FROM quiz_questions qq WHERE qq.quiz_id = z.id)
ON CONFLICT (quiz_id, question_id) DO NOTHING;
