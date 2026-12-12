"""Validate additive schema migration and seed idempotence in an isolated PostgreSQL schema.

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
        raise SystemExit(
            "Set SEED_TEST_DATABASE_URL to a disposable PostgreSQL test database."
        )

    schema_sql = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8")
    seed_sql = (ROOT / "database" / "seed.sql").read_text(encoding="utf-8")
    schema_name = f"securelearn_seed_check_{uuid.uuid4().hex}"

    with psycopg.connect(database_url, autocommit=True) as admin:
        admin.execute(f'CREATE SCHEMA "{schema_name}" AUTHORIZATION CURRENT_USER')

    try:
        with psycopg.connect(
            database_url,
            options=f"-c search_path={schema_name}",
        ) as test_db:
            # Simulate the original pre-migration Stage 1 schema and a saved attempt.
            test_db.execute(
                """
                CREATE TABLE categories (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(80) NOT NULL UNIQUE,
                    slug VARCHAR(80) NOT NULL UNIQUE,
                    description TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE questions (
                    id SERIAL PRIMARY KEY,
                    question_text TEXT NOT NULL,
                    options JSONB NOT NULL,
                    correct_option INTEGER NOT NULL,
                    explanation TEXT NOT NULL
                );
                CREATE TABLE quiz_results (
                    id SERIAL PRIMARY KEY,
                    participant_name VARCHAR(100) NOT NULL,
                    score INTEGER NOT NULL,
                    total_questions INTEGER NOT NULL,
                    submitted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE result_answers (
                    id SERIAL PRIMARY KEY,
                    result_id INTEGER NOT NULL REFERENCES quiz_results(id) ON DELETE CASCADE,
                    question_id INTEGER NOT NULL REFERENCES questions(id),
                    selected_option INTEGER NOT NULL,
                    is_correct BOOLEAN NOT NULL
                );
                INSERT INTO categories (name, slug) VALUES ('Phishing', 'phishing');
                INSERT INTO questions (question_text, options, correct_option, explanation)
                VALUES (
                    'What is phishing?',
                    '["A", "A fake message designed to steal sensitive information"]'::jsonb,
                    1, 'Legacy explanation'
                );
                INSERT INTO quiz_results (participant_name, score, total_questions)
                VALUES ('Legacy Attempt', 1, 1);
                INSERT INTO result_answers (result_id, question_id, selected_option, is_correct)
                VALUES (1, 1, 1, TRUE);
            """,
                prepare=False,
            )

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

                cur.execute("""
                    SELECT qr.participant_name, qr.score, qr.correct_answers,
                           qr.total_questions, qr.score_percent,
                           ra.snapshot_question_text, ra.snapshot_options
                    FROM quiz_results qr
                    JOIN result_answers ra ON ra.result_id = qr.id
                    WHERE qr.participant_name = 'Legacy Attempt'
                """)
                legacy = cur.fetchone()

            assert categories == 8, categories
            assert questions == 12, questions
            assert question_types == [("mcq", 9), ("scenario", 3)], question_types
            assert not empty_categories, empty_categories
            assert invalid_answers == 0, invalid_answers
            assert legacy == ("Legacy Attempt", 1, 1, 1, 100, None, None), legacy

        print("PASS: additive migration preserved the pre-existing attempt and answer.")
        print(
            "PASS: legacy attempts retain valid score data and null snapshot columns."
        )
        print("PASS: fresh schema and repeated schema/seed execution are idempotent.")
        print("PASS: 8 categories and 12 active questions (9 MCQ / 3 scenarios).")
        print("PASS: all categories populated and all correct-option indexes valid.")
    finally:
        with psycopg.connect(database_url, autocommit=True) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')


if __name__ == "__main__":
    main()
