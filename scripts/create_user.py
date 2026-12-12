"""Create or reset an account from the command line.

Usage:
    DATABASE_URL=... python scripts/create_user.py --username alice --role student
    DATABASE_URL=... python scripts/create_user.py --username admin --role admin --reset

The password is read from the ACCOUNT_PASSWORD environment variable when it is set, so it
never has to appear in shell history. Otherwise it is asked for twice, without echo.
Passwords are stored as werkzeug hashes.
"""

import argparse
import getpass
import os
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import auth


def read_password():
    from_env = os.environ.get("ACCOUNT_PASSWORD")
    if from_env:
        return from_env
    first = getpass.getpass("Password: ")
    second = getpass.getpass("Repeat password: ")
    if first != second:
        raise SystemExit("The two passwords do not match.")
    return first


def main():
    parser = argparse.ArgumentParser(
        description="Create or reset a SecureLearn account."
    )
    parser.add_argument("--username", required=True)
    parser.add_argument("--display-name", default="")
    parser.add_argument("--role", choices=auth.ROLES, default="student")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Replace the password of an existing account.",
    )
    arguments = parser.parse_args()

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise SystemExit("DATABASE_URL is not set.")

    password = read_password()
    problem = auth.password_problem(password)
    if problem:
        raise SystemExit(problem)

    with psycopg.connect(database_url) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT id FROM users WHERE lower(username) = lower(%s)",
            (arguments.username,),
        )
        existing = cur.fetchone()
        if existing and not arguments.reset:
            raise SystemExit(
                f"{arguments.username} already exists. Use --reset to replace its password."
            )
        if existing:
            cur.execute(
                """UPDATE users SET password_hash = %s, password_changed_at = CURRENT_TIMESTAMP,
                failed_attempts = 0, locked_until = NULL WHERE id = %s""",
                (auth.hash_password(password), existing[0]),
            )
            print(f"Password replaced for {arguments.username}.")
        else:
            cur.execute(
                """INSERT INTO users (username, display_name, password_hash, role,
                password_changed_at) VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)""",
                (
                    arguments.username,
                    arguments.display_name,
                    auth.hash_password(password),
                    arguments.role,
                ),
            )
            print(
                f"Account {arguments.username} created with the {arguments.role} role."
            )


if __name__ == "__main__":
    main()
