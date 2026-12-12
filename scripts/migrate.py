"""Apply the database migrations in order, once each."""

import argparse
import os
import sys
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent
MIGRATIONS = sorted((ROOT / "database").glob("migration_*.sql"))
ORDER = [
    "migration_dynamic_quiz.sql",
    "migration_quizzes_backups.sql",
    "migration_question_bank.sql",
    "migration_users.sql",
    "migration_question_types.sql",
    "migration_more_types.sql",
    "migration_exam_modes.sql",
    "migration_activity_analytics.sql",
    "migration_feedback.sql",
    "migration_version_history.sql",
    "migration_quiz_display_rules.sql",
    "migration_attempt_lifecycle.sql",
    "migration_lms_foundation.sql",
    "migration_legacy_attempt_recovery.sql",
]


def migrations():
    """Return migrations in dependency order."""
    by_name = {path.name: path for path in MIGRATIONS}
    missing = [name for name in ORDER if name not in by_name]
    if missing:
        raise SystemExit(f"Missing migration file(s): {', '.join(missing)}")
    return [by_name[name] for name in ORDER]


LEDGER = """CREATE TABLE IF NOT EXISTS schema_migrations (
    filename VARCHAR(120) PRIMARY KEY,
    applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
)"""


def connect():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL is not set.")
    return psycopg.connect(url)


def applied(conn):
    with conn.cursor() as cur:
        cur.execute(LEDGER)
        conn.commit()
        cur.execute("SELECT filename FROM schema_migrations")
        return {row[0] for row in cur.fetchall()}


def main():
    parser = argparse.ArgumentParser(
        description="Apply the SecureLearn migrations in order."
    )
    parser.add_argument(
        "--status", action="store_true", help="list the migrations and exit"
    )
    arguments = parser.parse_args()

    with connect() as conn:
        done = applied(conn)
        for path in migrations():
            state = "applied" if path.name in done else "pending"
            if arguments.status:
                print(f"{state:8} {path.name}")
                continue
            if path.name in done:
                continue
            sql = path.read_text(encoding="utf-8")
            with conn.cursor() as cur:
                cur.execute(sql)
                cur.execute(
                    "INSERT INTO schema_migrations (filename) VALUES (%s) "
                    "ON CONFLICT (filename) DO NOTHING",
                    (path.name,),
                )
            conn.commit()
            print(f"applied  {path.name}")


if __name__ == "__main__":
    sys.exit(main())
