-- SecureLearn LMS foundation: courses, lesson ordering, and per-student progress.
-- Additive only. Existing content, quiz links, and result history are preserved.

ALTER TABLE awareness_modules
    ADD COLUMN IF NOT EXISTS course_id INTEGER,
    ADD COLUMN IF NOT EXISTS sort_order INTEGER NOT NULL DEFAULT 0;

ALTER TABLE quizzes
    ADD COLUMN IF NOT EXISTS sort_order INTEGER NOT NULL DEFAULT 0;

INSERT INTO categories (name, slug, description, is_active)
VALUES
    ('Software Updates', 'software-updates', 'Software updates and patch management awareness.', TRUE),
    ('Removable Media', 'removable-media', 'Removable media and USB device safety.', TRUE),
    ('Remote Work', 'remote-work', 'Remote work and home office security.', TRUE),
    ('Cloud Security', 'cloud-security', 'Cloud account security and access control.', TRUE),
    ('AI Scams', 'ai-scams', 'AI-enabled scams, deepfakes and synthetic deception.', TRUE)
ON CONFLICT (name) DO NOTHING;

UPDATE awareness_modules m
SET course_id = c.id
FROM categories c
WHERE lower(trim(c.name)) = lower(trim(m.category))
  AND m.course_id IS NULL;

UPDATE awareness_modules m
SET course_id = c.id
FROM categories c
WHERE (
       (m.id = 7 AND c.slug = 'software-updates')
    OR (m.id = 9 AND c.slug = 'removable-media')
    OR (m.id = 12 AND c.slug = 'remote-work')
    OR (m.id = 13 AND c.slug = 'cloud-security')
    OR (m.id = 15 AND c.slug = 'ai-scams')
)
AND m.course_id IS NULL;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM awareness_modules WHERE course_id IS NULL) THEN
        RAISE EXCEPTION 'LMS migration stopped: one or more lessons could not be mapped to a course.';
    END IF;
END $$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'awareness_modules_course_id_fkey'
          AND conrelid = 'awareness_modules'::regclass
    ) THEN
        ALTER TABLE awareness_modules
            ADD CONSTRAINT awareness_modules_course_id_fkey
            FOREIGN KEY (course_id) REFERENCES categories(id) ON DELETE RESTRICT;
    END IF;
END $$;

ALTER TABLE awareness_modules ALTER COLUMN course_id SET NOT NULL;

WITH ranked AS (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY course_id ORDER BY id) - 1 AS position
    FROM awareness_modules
)
UPDATE awareness_modules m
SET sort_order = ranked.position
FROM ranked
WHERE ranked.id = m.id AND m.sort_order = 0;

WITH ranked AS (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY category_id ORDER BY id) - 1 AS position
    FROM quizzes
)
UPDATE quizzes q
SET sort_order = ranked.position
FROM ranked
WHERE ranked.id = q.id AND q.sort_order = 0;

-- Preserve is_public values established by migration_users.sql.
-- Existing quizzes remain public; newly created quizzes keep the application default (private).
UPDATE quizzes SET passing_score = 70 WHERE passing_score IS NULL;

CREATE TABLE IF NOT EXISTS lesson_progress (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    module_id INTEGER NOT NULL REFERENCES awareness_modules(id) ON DELETE CASCADE,
    completed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT lesson_progress_user_module_unique UNIQUE (user_id, module_id)
);

CREATE INDEX IF NOT EXISTS idx_awareness_modules_course_order
    ON awareness_modules(course_id, sort_order, id);
CREATE INDEX IF NOT EXISTS idx_quizzes_course_order
    ON quizzes(category_id, sort_order, id);
CREATE INDEX IF NOT EXISTS idx_lesson_progress_user
    ON lesson_progress(user_id, completed_at DESC);
