"""Apply SecureLearn PostgreSQL migrations once, in dependency order, with drift checks."""

import argparse
import hashlib
import os
import sys
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent
DATABASE_DIR = ROOT / "database"
LOCK_KEY = 0x5345435552454C4E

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
    """Return every migration in explicit dependency order; reject omissions and extras."""
    by_name = {path.name: path for path in DATABASE_DIR.glob("migration_*.sql")}
    missing = [name for name in ORDER if name not in by_name]
    unlisted = sorted(set(by_name) - set(ORDER))
    if missing:
        raise SystemExit(f"Missing migration file(s): {', '.join(missing)}")
    if unlisted:
        raise SystemExit(f"Unlisted migration file(s): {', '.join(unlisted)}")
    return [by_name[name] for name in ORDER]


def checksum(path):
    """Return the SHA-256 digest of the exact migration bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_applied(paths, applied):
    """Return unknown, unverified, and drifted ledger entries without changing the DB."""
    by_name = {path.name: path for path in paths}
    unknown = sorted(set(applied) - set(by_name))
    unverified = sorted(name for name, digest in applied.items() if not digest)
    drifted = {
        name: (applied[name], checksum(by_name[name]))
        for name in applied
        if name in by_name
        and applied[name]
        and applied[name].strip() != checksum(by_name[name])
    }
    return unknown, unverified, drifted


def connect():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL is not set.")
    return psycopg.connect(url)


def ensure_base_schema(conn):
    """Fail clearly unless the Stage 1 base schema exists in the active search path."""
    required = ("categories", "questions", "quiz_results", "result_answers")
    with conn.cursor() as cur:
        missing = []
        for table in required:
            cur.execute("SELECT to_regclass(%s)", (table,))
            if cur.fetchone()[0] is None:
                missing.append(table)
    if missing:
        raise SystemExit(
            "Base schema is incomplete in the active search path: "
            + ", ".join(missing)
            + ". Apply database/schema.sql first; apply database/seed.sql for a populated install."
        )


def ensure_ledger(conn):
    """Create/upgrade the ledger. Existing rows without hashes are never trusted silently."""
    with conn.cursor() as cur:
        cur.execute(
            """CREATE TABLE IF NOT EXISTS schema_migrations (
                filename VARCHAR(120) PRIMARY KEY,
                checksum CHAR(64),
                applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        cur.execute(
            "ALTER TABLE schema_migrations ADD COLUMN IF NOT EXISTS checksum CHAR(64)"
        )
    conn.commit()


def read_ledger(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT filename, checksum FROM schema_migrations")
        return {
            name: digest.strip() if digest else None for name, digest in cur.fetchall()
        }


def acquire_lock(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_lock(%s)", (LOCK_KEY,))
    conn.commit()


def release_lock(conn):
    conn.rollback()
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_unlock(%s)", (LOCK_KEY,))
    conn.commit()


def adopt_existing_checksums(conn, paths, applied):
    """Explicitly adopt current file hashes for a previously un-hashed legacy ledger."""
    by_name = {path.name: path for path in paths}
    unknown = sorted(set(applied) - set(by_name))
    if unknown:
        raise SystemExit(
            "Cannot adopt checksums for unknown migration(s): " + ", ".join(unknown)
        )
    pending_adoption = [name for name, digest in applied.items() if not digest]
    with conn.cursor() as cur:
        for name in pending_adoption:
            cur.execute(
                "UPDATE schema_migrations SET checksum=%s WHERE filename=%s AND checksum IS NULL",
                (checksum(by_name[name]), name),
            )
    conn.commit()
    return pending_adoption


def main():
    parser = argparse.ArgumentParser(
        description="Apply SecureLearn migrations in explicit dependency order."
    )
    parser.add_argument(
        "--status", action="store_true", help="list migration state and exit"
    )
    parser.add_argument(
        "--adopt-existing-checksums",
        action="store_true",
        help=(
            "explicitly record current file hashes for legacy ledger rows with NULL hashes; "
            "use only after manually verifying those migrations were applied unchanged"
        ),
    )
    args = parser.parse_args()
    paths = migrations()

    with connect() as conn:
        acquire_lock(conn)
        try:
            ensure_base_schema(conn)
            ensure_ledger(conn)
            applied = read_ledger(conn)

            if args.adopt_existing_checksums:
                adopted = adopt_existing_checksums(conn, paths, applied)
                print(f"adopted {len(adopted)} existing migration checksum(s)")
                return 0

            unknown, unverified, drifted = verify_applied(paths, applied)
            if unknown:
                raise SystemExit(
                    "Ledger contains migration(s) absent from this source tree: "
                    + ", ".join(unknown)
                )
            if unverified:
                raise SystemExit(
                    "Ledger contains migration(s) without verified SHA-256 checksums: "
                    + ", ".join(unverified)
                    + ". Review the applied migration history, then run "
                    "--adopt-existing-checksums explicitly."
                )
            if drifted:
                details = "; ".join(
                    f"{name}: ledger={old}, file={new}"
                    for name, (old, new) in sorted(drifted.items())
                )
                raise SystemExit(
                    "Applied migration checksum drift detected: " + details
                )

            if args.status:
                for path in paths:
                    state = "applied" if path.name in applied else "pending"
                    digest = checksum(path)
                    print(f"{state:8} {path.name} sha256={digest}")
                return 0

            for path in paths:
                if path.name in applied:
                    continue
                digest = checksum(path)
                sql = path.read_text(encoding="utf-8")
                with conn.cursor() as cur:
                    cur.execute(sql)
                    cur.execute(
                        """INSERT INTO schema_migrations (filename, checksum)
                           VALUES (%s, %s)""",
                        (path.name, digest),
                    )
                conn.commit()
                print(f"applied  {path.name} sha256={digest}")

            final_ledger = read_ledger(conn)
            unknown, unverified, drifted = verify_applied(paths, final_ledger)
            if unknown or unverified or drifted:
                raise SystemExit(
                    "Migration ledger verification failed after application."
                )
            print(f"verified {len(final_ledger)} migration(s) with SHA-256 checksums")
            return 0
        finally:
            release_lock(conn)


if __name__ == "__main__":
    sys.exit(main())
