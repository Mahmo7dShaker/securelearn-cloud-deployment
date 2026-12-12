#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DB="securelearn_db"
BACKUP="$HOME/securelearn-backups/securelearn_db_pre_migrations.dump"

cd "$ROOT"

if [[ ! -s "$BACKUP" ]]; then
  echo "STOP: verified pre-migration backup not found: $BACKUP" >&2
  exit 1
fi
pg_restore -l "$BACKUP" >/dev/null
echo "Backup archive: OK"

echo "Requesting PostgreSQL administrator authentication..."
sudo -v
sudo -u postgres psql -X -d "$DB" -v ON_ERROR_STOP=1 -Atqc "SELECT current_database();" | grep -Fx "$DB" >/dev/null

before_questions="$(sudo -u postgres psql -X -d "$DB" -Atqc 'SELECT count(*) FROM questions')"
before_results="$(sudo -u postgres psql -X -d "$DB" -Atqc 'SELECT count(*) FROM quiz_results')"
before_answers="$(sudo -u postgres psql -X -d "$DB" -Atqc 'SELECT count(*) FROM result_answers')"
before_modules="$(sudo -u postgres psql -X -d "$DB" -Atqc 'SELECT count(*) FROM awareness_modules')"

sudo -u postgres psql -X -d "$DB" -v ON_ERROR_STOP=1 -c "
CREATE TABLE IF NOT EXISTS schema_migrations (
  filename VARCHAR(120) PRIMARY KEY,
  applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);"

migrations=(
  migration_dynamic_quiz.sql
  migration_quizzes_backups.sql
  migration_question_bank.sql
  migration_users.sql
  migration_question_types.sql
  migration_more_types.sql
  migration_exam_modes.sql
  migration_activity_analytics.sql
  migration_feedback.sql
  migration_version_history.sql
  migration_quiz_display_rules.sql
  migration_attempt_lifecycle.sql
  migration_lms_foundation.sql
  migration_legacy_attempt_recovery.sql
)

for migration in "${migrations[@]}"; do
  file="database/$migration"
  [[ -s "$file" ]] || { echo "STOP: missing migration $file" >&2; exit 1; }

  applied="$(sudo -u postgres psql -X -d "$DB" -Atqc "SELECT EXISTS (SELECT 1 FROM schema_migrations WHERE filename = '$migration')")"
  if [[ "$applied" == "t" ]]; then
    echo "already applied: $migration"
    continue
  fi

  echo "applying: $migration"
  sudo -u postgres psql -X -d "$DB" -v ON_ERROR_STOP=1 -1 -f "$file"
  sudo -u postgres psql -X -d "$DB" -v ON_ERROR_STOP=1 -c "INSERT INTO schema_migrations(filename) VALUES ('$migration') ON CONFLICT (filename) DO NOTHING;"
  echo "applied: $migration"
done

echo "Granting the application role access to application tables and sequences..."
sudo -u postgres psql -X -d "$DB" -v ON_ERROR_STOP=1 <<'SQL'
GRANT CONNECT ON DATABASE securelearn_db TO securelearn_app;
GRANT USAGE ON SCHEMA public TO securelearn_app;
GRANT SELECT, INSERT, UPDATE, DELETE, REFERENCES, TRIGGER ON ALL TABLES IN SCHEMA public TO securelearn_app;
GRANT USAGE, SELECT, UPDATE ON ALL SEQUENCES IN SCHEMA public TO securelearn_app;
GRANT SELECT, INSERT, UPDATE ON TABLE schema_migrations TO securelearn_app;
SQL

echo "Validating preserved records and LMS relationships..."
after_questions="$(sudo -u postgres psql -X -d "$DB" -Atqc 'SELECT count(*) FROM questions')"
after_results="$(sudo -u postgres psql -X -d "$DB" -Atqc 'SELECT count(*) FROM quiz_results')"
after_answers="$(sudo -u postgres psql -X -d "$DB" -Atqc 'SELECT count(*) FROM result_answers')"
after_modules="$(sudo -u postgres psql -X -d "$DB" -Atqc 'SELECT count(*) FROM awareness_modules')"

[[ "$before_questions" == "$after_questions" ]] || { echo "STOP: question count changed." >&2; exit 1; }
[[ "$before_results" == "$after_results" ]] || { echo "STOP: quiz result count changed." >&2; exit 1; }
[[ "$before_answers" == "$after_answers" ]] || { echo "STOP: answer count changed." >&2; exit 1; }
[[ "$before_modules" == "$after_modules" ]] || { echo "STOP: lesson count changed." >&2; exit 1; }

lessons_without_course="$(sudo -u postgres psql -X -d "$DB" -Atqc 'SELECT count(*) FROM awareness_modules WHERE course_id IS NULL')"
private_existing_quizzes="$(sudo -u postgres psql -X -d "$DB" -Atqc 'SELECT count(*) FROM quizzes WHERE is_public IS DISTINCT FROM TRUE')"
[[ "$lessons_without_course" == 0 ]] || { echo "STOP: $lessons_without_course lessons have no course." >&2; exit 1; }
[[ "$private_existing_quizzes" == 0 ]] || { echo "STOP: $private_existing_quizzes migrated quizzes are not public." >&2; exit 1; }

sudo -u postgres psql -X -d "$DB" -v ON_ERROR_STOP=1 -P pager=off <<'SQL'
SELECT filename, applied_at FROM schema_migrations ORDER BY applied_at, filename;
SELECT 'categories' AS table_name, count(*) FROM categories
UNION ALL SELECT 'questions', count(*) FROM questions
UNION ALL SELECT 'quizzes', count(*) FROM quizzes
UNION ALL SELECT 'users', count(*) FROM users
UNION ALL SELECT 'awareness_modules', count(*) FROM awareness_modules
UNION ALL SELECT 'lesson_progress', count(*) FROM lesson_progress
UNION ALL SELECT 'quiz_results', count(*) FROM quiz_results
UNION ALL SELECT 'result_answers', count(*) FROM result_answers;
SELECT count(*) AS lessons_without_course FROM awareness_modules WHERE course_id IS NULL;
SELECT count(*) AS existing_quizzes_not_public FROM quizzes WHERE is_public IS DISTINCT FROM TRUE;
SQL

echo "PASS: original questions, results, answers, and lessons were preserved."
echo "PASS: all migrations completed and application grants were applied."
