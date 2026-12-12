"""Accounts: password hashing, sign-in, sessions and role checks.

Every person who signs in has a row in `users`. A password is stored only as a
werkzeug hash, never in clear text. Repeated failures lock that account for five
minutes; the lock lives in the database so a fresh browser does not clear it.
"""

import secrets
from functools import wraps

from flask import current_app, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import get_db_connection

USER_ID_KEY = "user_id"
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_SECONDS = 300
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 200
ROLES = ("admin", "student")

# The dashboard warns while either seeded account still uses its initial password.
DEMO_PASSWORDS = {"admin": "Admin-Demo-2026!", "student": "Student-Demo-2026!"}

# A fixed throwaway hash so an unknown username costs the same time as a wrong password.
_DUMMY_HASH = (
    "scrypt:32768:8:1$xSSfrp1YRA83cffD$e688fa31902b0a32e711468277e311885df63cf7726aef8439b7dcb1c6e0d0b8"
    "34abbde7d5778a8a7822152d9174629656c66655b62481a0435f5eec3fe97f6f"
)


def hash_password(value):
    return generate_password_hash(value)


def verify_password(password_hash, value):
    if not password_hash or not isinstance(value, str):
        return False
    try:
        return check_password_hash(password_hash, value)
    except (TypeError, ValueError, AttributeError, IndexError):  # malformed stored hash
        return False


def password_problem(password):
    """Return a human-readable problem with a new password, or None when it is usable."""
    if not isinstance(password, str) or not password:
        return "Choose a password."
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Use at least {MIN_PASSWORD_LENGTH} characters."
    if len(password) > MAX_PASSWORD_LENGTH:
        return f"Use at most {MAX_PASSWORD_LENGTH} characters."
    if not any(character.isalpha() for character in password):
        return "Use at least one letter."
    if not any(character.isdigit() for character in password):
        return "Use at least one digit."
    return None


def authenticate(username, password):
    """Check a username and password. Returns (user_row, error_message)."""
    username = (username or "").strip()
    password = password or ""
    if not username or not password:
        return None, "Enter your username and password."
    with get_db_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT id, username, display_name, role, is_active, password_hash,
            failed_attempts, password_changed_at,
            (locked_until IS NOT NULL AND locked_until > CURRENT_TIMESTAMP) AS is_locked,
            COALESCE(CEIL(EXTRACT(EPOCH FROM (locked_until - CURRENT_TIMESTAMP)))::int, 0) AS lock_seconds
            FROM users WHERE lower(username) = lower(%s)""",
            (username,),
        )
        user = cur.fetchone()
        if user is None:
            verify_password(_DUMMY_HASH, password)
            return None, "Incorrect username or password."
        if user["is_locked"]:
            seconds = max(1, int(user["lock_seconds"] or 0))
            return None, f"Too many incorrect attempts. Try again in {seconds} seconds."
        if not user["is_active"]:
            return None, "This account is disabled. Ask the administrator."
        if verify_password(user["password_hash"], password):
            cur.execute(
                """UPDATE users SET failed_attempts = 0, locked_until = NULL,
                last_login_at = CURRENT_TIMESTAMP WHERE id = %s""",
                (user["id"],),
            )
            return user, None
        attempts = int(user["failed_attempts"] or 0) + 1
        if attempts >= MAX_FAILED_ATTEMPTS:
            cur.execute(
                """UPDATE users SET failed_attempts = 0,
                locked_until = CURRENT_TIMESTAMP + make_interval(secs => %s) WHERE id = %s""",
                (LOCKOUT_SECONDS, user["id"]),
            )
            return (
                None,
                "Too many incorrect attempts. This account is locked for 5 minutes.",
            )
        cur.execute(
            "UPDATE users SET failed_attempts = %s WHERE id = %s",
            (attempts, user["id"]),
        )
        return None, "Incorrect username or password."


def sign_in(user):
    """Start a signed-in session. Any previous session state is dropped first."""
    session.clear()
    session[USER_ID_KEY] = user["id"]
    session["_csrf_token"] = secrets.token_urlsafe(32)


def sign_out():
    session.pop(USER_ID_KEY, None)


def load_current_user():
    """before_request hook: resolve the signed-in account from the database."""
    g.user = None
    user_id = session.get(USER_ID_KEY)
    if not isinstance(user_id, int):
        return
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT id, username, display_name, role, is_active, password_changed_at
                FROM users WHERE id = %s""",
                (user_id,),
            )
            user = cur.fetchone()
    except Exception:
        current_app.logger.exception("The signed-in account could not be loaded.")
        return
    if user is None or not user["is_active"]:
        session.pop(USER_ID_KEY, None)
        return
    g.user = user


def current_user():
    return getattr(g, "user", None)


def is_admin():
    user = current_user()
    return bool(user and user["role"] == "admin")


def is_student():
    user = current_user()
    return bool(user and user["role"] == "student")


def safe_next(value, fallback_endpoint="main.index"):
    """Only same-site paths may be used as a post-sign-in destination."""
    if (
        isinstance(value, str)
        and value.startswith("/")
        and not value.startswith("//")
        and not value.startswith("/\\")
    ):
        return value
    return url_for(fallback_endpoint)


def _login_redirect():
    target = request.path
    if request.query_string:
        target = f"{target}?{request.query_string.decode('utf-8', 'replace')}"
    return redirect(url_for("auth.login", next=target))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            return _login_redirect()
        return view(*args, **kwargs)

    return wrapped


def participant_required(view):
    """A signed-in person may take a quiz: a student, or an admin previewing one."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            return _login_redirect()
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = current_user()
        if user is None:
            return _login_redirect()
        if user["role"] != "admin":
            return render_template("forbidden.html"), 403
        return view(*args, **kwargs)

    return wrapped


def demo_password_still_in_use(user):
    """True while a seeded demo account has never had its password changed."""
    if not user:
        return False
    return (
        user["username"] in DEMO_PASSWORDS and user.get("password_changed_at") is None
    )
