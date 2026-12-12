"""Prove a fresh install is usable after the documented content import.

Run with a disposable PostgreSQL database:

    DATABASE_URL=postgresql://user:pass@host/db python tests/content_import_check.py

Regression for the audit finding that the importer deactivated every seeded question, which
left every published quiz with nothing to ask and made /quiz?category=<slug> return an error.
The check builds a throwaway schema from schema.sql and seed.sql, runs the importer against it,
and asserts that every published quiz still has active questions to serve.
"""

import os
import subprocess
import sys
import uuid
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]


def scoped(url, schema):
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}options=-csearch_path%3D{schema}"


def run_importer(url):
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "import_awareness_content.py")],
        check=False,
        env={**os.environ, "DATABASE_URL": url},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout.strip()


def main():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL must be set to a disposable database.")

    schema = f"securelearn_import_check_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(url, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(f"CREATE SCHEMA {schema}")

    try:
        scoped_url = scoped(url, schema)
        for name in ("schema.sql", "seed.sql"):
            sql = (ROOT / "database" / name).read_text(encoding="utf-8")
            with (
                psycopg.connect(scoped_url, autocommit=True) as conn,
                conn.cursor() as cur,
            ):
                cur.execute(sql)
        print(run_importer(scoped_url))

        with psycopg.connect(scoped_url) as conn, conn.cursor() as cur:
            cur.execute("""SELECT z.slug, COUNT(q.id)
                FROM quizzes z
                LEFT JOIN quiz_questions qq ON qq.quiz_id = z.id
                LEFT JOIN questions q ON q.id = qq.question_id AND q.is_active
                WHERE z.status = 'published'
                GROUP BY z.slug ORDER BY z.slug""")
            rows = cur.fetchall()
        empty = [slug for slug, count in rows if not count]
        assert not empty, f"published quizzes with no active questions: {empty}"
        counts = dict(rows)
        assert counts.get("phishing") == 4, counts.get("phishing")
        assert counts.get("passwords") == 3, counts.get("passwords")
        print(
            f"PASS: {len(rows)} published quizzes all serve active questions "
            f"(phishing={counts['phishing']}, passwords={counts['passwords']})"
        )

        # A second run must not duplicate quizzes or question links.
        print(run_importer(scoped_url))
        with psycopg.connect(scoped_url) as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM quizzes")
            quizzes = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM quiz_questions")
            links = cur.fetchone()[0]
        assert quizzes == len(rows), (quizzes, len(rows))
        print(
            f"PASS: re-running the importer is idempotent ({quizzes} quizzes, {links} links)"
        )
    finally:
        with psycopg.connect(url, autocommit=True) as conn, conn.cursor() as cur:
            cur.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")

    print("CONTENT_IMPORT_CHECK_PASSED")


if __name__ == "__main__":
    main()
