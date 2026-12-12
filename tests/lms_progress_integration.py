"""End-to-end LMS progress test in a disposable PostgreSQL schema.

Uses the configured database only to create and drop a uniquely named schema.
No tables or records in public are modified.
"""

import os
import re
import sys
import uuid
from pathlib import Path
from urllib.parse import quote

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

from app import create_app  # noqa: E402


def scoped_url(base, schema):
    separator = "&" if "?" in base else "?"
    return f"{base}{separator}options={quote('-csearch_path=' + schema)}"


def main():
    base = os.environ.get("DATABASE_URL")
    if not base:
        raise SystemExit("DATABASE_URL is required.")
    schema = f"securelearn_lms_check_{uuid.uuid4().hex[:12]}"
    schema_sql = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8")
    seed_sql = (ROOT / "database" / "seed.sql").read_text(encoding="utf-8")
    migration = (ROOT / "database" / "migration_lms_foundation.sql").read_text(
        encoding="utf-8"
    )
    legacy_attempt_migration = (
        ROOT / "database" / "migration_legacy_attempt_recovery.sql"
    ).read_text(encoding="utf-8")

    with psycopg.connect(base, autocommit=True) as admin:
        admin.execute(f'CREATE SCHEMA "{schema}" AUTHORIZATION CURRENT_USER')

    url = scoped_url(base, schema)
    try:
        with psycopg.connect(url) as conn:
            conn.execute(schema_sql, prepare=False)
            conn.execute(seed_sql, prepare=False)
            conn.execute(migration, prepare=False)
            conn.execute(legacy_attempt_migration, prepare=False)
            conn.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
                filename VARCHAR(120) PRIMARY KEY,
                applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            conn.execute(
                "INSERT INTO schema_migrations(filename) VALUES ('migration_lms_foundation.sql')"
            )

            conn.execute("""INSERT INTO categories(name,slug,description,is_active)
                VALUES ('LMS Progress Test','lms-progress-test',
                        'Disposable integration course.',TRUE) RETURNING id""")
            course_id = conn.execute(
                "SELECT id FROM categories WHERE slug='lms-progress-test'"
            ).fetchone()[0]

            content = {
                "id": 999,
                "title": "Test lesson",
                "summary": "A test lesson.",
                "what_is_it": "Test content",
                "why_it_matters": "Verify progress.",
                "warning_signs": ["Unexpected messages"],
                "safe_practices": ["Verify the sender"],
                "what_to_do": "Report it",
            }
            conn.execute(
                """INSERT INTO awareness_modules
                (id,title,category,summary,content_json,is_active,course_id,sort_order)
                VALUES (999,'LMS Test Lesson','LMS Progress Test','A test lesson.',
                        %s::jsonb,TRUE,%s,0)""",
                (__import__("json").dumps(content), course_id),
            )

            question_id = conn.execute(
                """INSERT INTO questions
                (category_id,question_text,options,correct_option,correct_options,
                 explanation,question_type,is_active)
                VALUES (%s,'Which action is safest?','["Ignore it","Verify through a trusted channel"]'::jsonb,
                        1,ARRAY[1],'Verify through a trusted channel.','mcq',TRUE)
                RETURNING id""",
                (course_id,),
            ).fetchone()[0]

            quiz_id = conn.execute(
                """INSERT INTO quizzes
                (slug,title,description,category_id,difficulty,status,questions_per_quiz,
                 passing_score,is_public,mode,allow_retakes,sort_order)
                VALUES ('lms-progress-test','LMS Progress Test Quiz','One-question test.',
                        %s,'beginner','published',1,70,FALSE,'practice',TRUE,0)
                RETURNING id""",
                (course_id,),
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO quiz_questions(quiz_id,question_id,position) VALUES (%s,%s,0)",
                (quiz_id, question_id),
            )

            student_id = conn.execute(
                "SELECT id FROM users WHERE username='student'"
            ).fetchone()[0]
        print("SETUP: disposable schema, course, lesson, quiz and question created")

        app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "lms-progress-integration",
                "DATABASE_URL": url,
            }
        )
        client = app.test_client()
        login_page = client.get("/login")
        csrf_match = re.search(
            rb'name="_csrf_token"\s+value="([^"]+)"', login_page.data
        )
        assert csrf_match, "login CSRF token missing"
        signed = client.post(
            "/login",
            data={
                "_csrf_token": csrf_match.group(1).decode(),
                "username": "student",
                "password": "Student-Demo-2026!",
            },
        )
        assert signed.status_code == 302, signed.status_code

        dashboard = client.get("/my-learning")
        assert dashboard.status_code == 200
        assert b"LMS Progress Test" in dashboard.data
        assert b"0%" in dashboard.data
        print("STUDENT: new course appears at 0%")

        detail = client.get(f"/courses/{course_id}")
        assert detail.status_code == 200 and b"0%" in detail.data

        lesson = client.get("/academy/999")
        assert lesson.status_code == 200
        with client.session_transaction() as session:
            csrf = session["_csrf_token"]
        completed = client.post("/academy/999/complete", data={"_csrf_token": csrf})
        assert completed.status_code == 302
        detail = client.get(f"/courses/{course_id}")
        assert detail.status_code == 200 and b"50%" in detail.data
        print("LESSON: manual completion saved; course progress is 50%")

        quiz_page = client.get("/quiz?category=lms-progress-test")
        assert quiz_page.status_code == 200
        match = re.search(rb'name="quiz_snapshot"\s+value="([^"]+)"', quiz_page.data)
        assert match, "quiz snapshot missing"
        snapshot = match.group(1).decode()
        with client.session_transaction() as session:
            csrf = session["_csrf_token"]

        failed = client.post(
            "/submit",
            data={
                "_csrf_token": csrf,
                "quiz_snapshot": snapshot,
                f"question_{question_id}": "0",
            },
        )
        assert failed.status_code == 302
        detail = client.get(f"/courses/{course_id}")
        assert b"50%" in detail.data
        with psycopg.connect(url) as conn:
            failure = conn.execute(
                """SELECT passed,score_percent,passing_score
                FROM quiz_results WHERE quiz_id=%s ORDER BY id DESC LIMIT 1""",
                (quiz_id,),
            ).fetchone()
        assert failure == (False, 0, 70), failure
        print("QUIZ: failed attempt saved, but progress remains 50%")

        quiz_page = client.get("/quiz?category=lms-progress-test")
        match = re.search(rb'name="quiz_snapshot"\s+value="([^"]+)"', quiz_page.data)
        snapshot = match.group(1).decode()
        with client.session_transaction() as session:
            csrf = session["_csrf_token"]
        passed = client.post(
            "/submit",
            data={
                "_csrf_token": csrf,
                "quiz_snapshot": snapshot,
                f"question_{question_id}": "1",
            },
        )
        assert passed.status_code == 302
        detail = client.get(f"/courses/{course_id}")
        assert detail.status_code == 200 and b"100%" in detail.data
        dashboard = client.get("/my-learning")
        assert b"100%" in dashboard.data
        with psycopg.connect(url) as conn:
            attempts = conn.execute(
                """SELECT COUNT(*),COUNT(*) FILTER(WHERE passed IS TRUE),
                MAX(passing_score) FROM quiz_results WHERE quiz_id=%s AND user_id=%s""",
                (quiz_id, student_id),
            ).fetchone()
            progress = conn.execute(
                """SELECT COUNT(*) FROM lesson_progress
                WHERE user_id=%s AND module_id=999""",
                (student_id,),
            ).fetchone()[0]
        assert attempts == (2, 1, 70), attempts
        assert progress == 1, progress
        print("QUIZ: passing attempt saved; one lesson + one passed quiz = 100%")
        print(
            "ATTEMPTS: failed and passed attempts retained; no duplicate progress rows"
        )
        print("LMS_PROGRESS_INTEGRATION_PASSED")
    finally:
        with psycopg.connect(base, autocommit=True) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')


if __name__ == "__main__":
    main()
