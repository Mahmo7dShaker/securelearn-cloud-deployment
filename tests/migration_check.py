"""Prove the documented migration order works on an existing database and on a fresh one.

Run with a disposable PostgreSQL database:

    DATABASE_URL=postgresql://user:pass@host/db python tests/migration_check.py

The script builds two throwaway schemas:
  * legacy - the original handoff schema and seed (no dynamic-platform tables)
  * fresh  - the delivered schema.sql and seed.sql
and then applies every database/migration_*.sql in the explicit dependency order to both, twice, checking
that no row of existing content is lost.
"""

import os
import sys
import uuid
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
LEGACY = ROOT.parent / "orig" / "database"
if not LEGACY.exists():
    LEGACY = ROOT / "tests" / "fixtures" / "legacy_stage1_2026-11-28"
from migrate import migrations as ordered_migrations  # noqa: E402

MIGRATIONS = ordered_migrations()


def scoped(url, schema):
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}options=-csearch_path%3D{schema}"


def counts(conn):
    result = {}
    with conn.cursor() as cur:
        for table in ("categories", "questions", "quiz_results"):
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            result[table] = cur.fetchone()[0]
    return result


def build(url, schema, schema_file, seed_file):
    with psycopg.connect(url, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        cur.execute(f"CREATE SCHEMA {schema}")
    with (
        psycopg.connect(scoped(url, schema), autocommit=True) as conn,
        conn.cursor() as cur,
    ):
        cur.execute(Path(schema_file).read_text(encoding="utf-8"))
        if seed_file and Path(seed_file).exists():
            cur.execute(Path(seed_file).read_text(encoding="utf-8"))


def apply_migrations(url, schema):
    with psycopg.connect(scoped(url, schema), autocommit=True) as conn:
        for path in MIGRATIONS:
            with conn.cursor() as cur:
                cur.execute(path.read_text(encoding="utf-8"))
    return [path.name for path in MIGRATIONS]


def main():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL must point at a disposable database.")

    if not LEGACY.exists():
        print(f"SKIP: no original handoff schema at {LEGACY}")
        return 0

    for label, schema_file, seed_file in (
        ("legacy", LEGACY / "schema.sql", LEGACY / "seed.sql"),
        ("fresh", ROOT / "database" / "schema.sql", ROOT / "database" / "seed.sql"),
    ):
        schema = f"mig_{label}_{uuid.uuid4().hex[:8]}"
        build(url, schema, schema_file, seed_file)
        with psycopg.connect(scoped(url, schema)) as conn:
            before = counts(conn)
        applied = apply_migrations(url, schema)
        with psycopg.connect(scoped(url, schema)) as conn:
            after = counts(conn)
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM questions WHERE correct_options IS NULL"
                )
                missing = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM quizzes")
                quizzes = cur.fetchone()[0]
        assert after["categories"] >= before["categories"], (label, before, after)
        assert after["questions"] >= before["questions"], (label, before, after)
        assert after["quiz_results"] == before["quiz_results"], (label, before, after)
        assert missing == 0, f"{label}: {missing} questions have no correct_options"
        assert quizzes >= 1, f"{label}: no quizzes after the migration"
        apply_migrations(url, schema)
        with psycopg.connect(scoped(url, schema)) as conn:
            again = counts(conn)
        assert again == after, (label, after, again)
        print(
            f"PASS: {label} database survived {len(applied)} migrations in order, twice, "
            f"with content intact ({after})"
        )
        with psycopg.connect(url, autocommit=True) as conn, conn.cursor() as cur:
            cur.execute(f"DROP SCHEMA {schema} CASCADE")
    print("MIGRATION_CHECK_PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
