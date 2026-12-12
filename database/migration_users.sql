-- Increment E: real accounts (admin and student) replacing the shared ADMIN_PIN.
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

-- Existing quizzes keep working without a sign-in, exactly as they did before this migration.
UPDATE quizzes SET is_public = TRUE WHERE is_public = FALSE;

INSERT INTO users (username, display_name, password_hash, role)
VALUES
    ('admin', 'Content administrator',
     'scrypt:32768:8:1$S3R0uKs25K6ifHmK$31d7f0c74e2b1564833757925a67222df56823aad1a65e3493a7d73cf96699b142fe1580b525c4bc5759418099a6a1587b7b7378e118dc28714a0927a2d99195',
     'admin'),
    ('student', 'Demo student',
     'scrypt:32768:8:1$AVxEpfMf5GIfwCKT$fd5dbe31459d08d622f44ee72f41e520d2ae95b8f74e039dafc185c7e0a1ac6c318efa6ef6d61bded1d79fee6cbf6d0d261b361fe606a70e7042c25fb2ece596',
     'student')
ON CONFLICT (lower(username)) DO NOTHING;
