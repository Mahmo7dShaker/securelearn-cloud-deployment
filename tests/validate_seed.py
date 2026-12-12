"""Validate schema and seed SQL inside a temporary isolated PostgreSQL schema.

Set SEED_TEST_DATABASE_URL to a disposable/test database before running.
The script creates and drops only its uniquely named validation schema.
"""
import os
import uuid
from pathlib import Path

import psycopg


ROOT = Path(__file__).resolve().parents[1]


def main():
    database_url = os.environ.get("SEED_TEST_DATABASE_URL")
    if not database_url:
        raise SystemExit("Set SEED_TEST_DATABASE_URL to a disposable PostgreSQL test database.")

    schema_sql = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8")
    seed_sql = (ROOT / "database" / "seed.sql").read_text(encoding="utf-8")
    schema_name = f"securelearn_seed_check_{uuid.uuid4().hex}"

    with psycopg.connect(database_url, autocommit=True) as admin:
        admin.execute(f"CREATE SCHEMA {schema_name} AUTHORIZATION CURRENT_USER")

    try:
        with psycopg.connect(
            database_url,
            options=f"-c search_path={schema_name}",
        ) as test_db:
            test_db.execute(schema_sql, prepare=False)
            test_db.execute(seed_sql, prepare=False)
            # Re-run both scripts to verify idempotence.
            test_db.execute(schema_sql, prepare=False)
            test_db.execute(seed_sql, prepare=False)

            with test_db.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM categories")
                categories = cur.fetchone()[0]

                cur.execute("SELECT COUNT(*) FROM questions WHERE is_active = TRUE")
                questions = cur.fetchone()[0]

                cur.execute("""
                    SELECT question_type, COUNT(*)
                    FROM questions
                    WHERE is_active = TRUE
                    GROUP BY question_type
                    ORDER BY question_type
                """)
                question_types = cur.fetchall()

                cur.execute("""
                    SELECT COUNT(*)
                    FROM categories c
                    LEFT JOIN questions q
                      ON q.category_id = c.id AND q.is_active = TRUE
                    GROUP BY c.id
                    HAVING COUNT(q.id) = 0
                """)
                empty_categories = cur.fetchall()

                cur.execute("""
                    SELECT COUNT(*)
                    FROM questions
                    WHERE correct_option < 0
                       OR correct_option >= jsonb_array_length(options)
                """)
                invalid_answers = cur.fetchone()[0]

            assert categories == 8, categories
            assert questions == 12, questions
            assert question_types == [("mcq", 9), ("scenario", 3)], question_types
            assert not empty_categories, empty_categories
            assert invalid_answers == 0, invalid_answers

        print("PASS: fresh schema, 8 categories, 12 questions (9 MCQ / 3 scenarios).")
        print("PASS: seed/schema re-runnable; no duplicate questions or empty categories.")
        print("PASS: every correct-option index is within its options array.")
    finally:
        with psycopg.connect(database_url, autocommit=True) as admin:
            admin.execute(f"DROP SCHEMA IF EXISTS {schema_name} CASCADE")


if __name__ == "__main__":
    main()
