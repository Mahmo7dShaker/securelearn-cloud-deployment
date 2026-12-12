"""Account management for administrators: create, reset, enable and disable."""

import hmac

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app import activity, auth
from app.db import get_db_connection

admin_users_bp = Blueprint("admin_users", __name__, url_prefix="/admin/users")


def _valid_csrf_token():
    supplied = request.form.get("_csrf_token", "")
    expected = session.get("_csrf_token", "")
    return bool(supplied and expected and hmac.compare_digest(supplied, expected))


def _csrf_rejected():
    return "Invalid or expired form token. Reload the page and try again.", 400


def _user_rows(cursor):
    cursor.execute("""SELECT id, username, display_name, role, is_active, created_at,
        last_login_at, password_changed_at, locked_until > CURRENT_TIMESTAMP AS is_locked
        FROM users ORDER BY role, username""")
    return cursor.fetchall()


def _render(cur, errors=None, values=None):
    return render_template(
        "admin_users.html",
        users=_user_rows(cur),
        errors=errors or [],
        values=values or {},
        demo_usernames=tuple(auth.DEMO_PASSWORDS),
        active_page="users",
    )


@admin_users_bp.get("")
@auth.admin_required
def user_list():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            return _render(cur)
    except Exception:
        current_app.logger.exception("The account list could not load.")
        return render_template("error.html"), 503


@admin_users_bp.post("/new")
@auth.admin_required
def user_create():
    if not _valid_csrf_token():
        return _csrf_rejected()
    username = (request.form.get("username") or "").strip()
    display_name = (request.form.get("display_name") or "").strip()[:100]
    role = (request.form.get("role") or "student").strip().lower()
    password = request.form.get("password") or ""
    values = {"username": username, "display_name": display_name, "role": role}

    errors = []
    if not 3 <= len(username) <= 40:
        errors.append("The username must be 3 to 40 characters.")
    elif not all(character.isalnum() or character in "._-" for character in username):
        errors.append(
            "Use letters, digits, dots, dashes or underscores in the username."
        )
    if role not in auth.ROLES:
        errors.append("Choose the account type.")
    problem = auth.password_problem(password)
    if problem:
        errors.append(problem)

    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            if not errors:
                cur.execute(
                    "SELECT id FROM users WHERE lower(username) = lower(%s)",
                    (username,),
                )
                if cur.fetchone() is not None:
                    errors.append(f"The username {username} is already taken.")
            if errors:
                return _render(cur, errors, values), 400
            cur.execute(
                """INSERT INTO users (username, display_name, password_hash, role,
                password_changed_at) VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)""",
                (username, display_name, auth.hash_password(password), role),
            )
        activity.record("create", "user", None, username)
        flash(f"Account {username} created.", "success")
        return redirect(url_for("admin_users.user_list"))
    except Exception:
        current_app.logger.exception("The account could not be created.")
        return render_template("error.html"), 503


@admin_users_bp.post("/<int:user_id>/password")
@auth.admin_required
def user_password(user_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    password = request.form.get("password") or ""
    problem = auth.password_problem(password)
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            if problem:
                return _render(cur, [problem]), 400
            cur.execute(
                """UPDATE users SET password_hash = %s, password_changed_at = CURRENT_TIMESTAMP,
                failed_attempts = 0, locked_until = NULL WHERE id = %s RETURNING username""",
                (auth.hash_password(password), user_id),
            )
            row = cur.fetchone()
            if row is None:
                return "Account not found", 404
        activity.record(
            "update", "user", user_id, f"password replaced for {row['username']}"
        )
        flash(f"Password replaced for {row['username']}.", "success")
        return redirect(url_for("admin_users.user_list"))
    except Exception:
        current_app.logger.exception("The password could not be replaced.")
        return render_template("error.html"), 503


@admin_users_bp.post("/<int:user_id>/status")
@auth.admin_required
def user_status(user_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    action = (request.form.get("action") or "").strip()
    if action not in ("enable", "disable"):
        return "Unknown action", 400
    me = auth.current_user()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, role, is_active FROM users WHERE id = %s",
                (user_id,),
            )
            target = cur.fetchone()
            if target is None:
                return "Account not found", 404
            if target["id"] == me["id"] and action == "disable":
                flash("You cannot disable the account you are signed in with.", "error")
                return redirect(url_for("admin_users.user_list"))
            if action == "disable" and target["role"] == "admin":
                cur.execute(
                    """SELECT COUNT(*)::int AS n FROM users
                    WHERE role = 'admin' AND is_active = TRUE AND id <> %s""",
                    (target["id"],),
                )
                if cur.fetchone()["n"] == 0:
                    flash(
                        "That is the last active administrator, so it cannot be disabled.",
                        "error",
                    )
                    return redirect(url_for("admin_users.user_list"))
            cur.execute(
                "UPDATE users SET is_active = %s, failed_attempts = 0, locked_until = NULL "
                "WHERE id = %s",
                (action == "enable", target["id"]),
            )
        activity.record(
            "update",
            "user",
            target["id"],
            f"{target['username']}: {'enabled' if action == 'enable' else 'disabled'}",
        )
        flash(
            f"{target['username']} is now {'enabled' if action == 'enable' else 'disabled'}.",
            "success",
        )
        return redirect(url_for("admin_users.user_list"))
    except Exception:
        current_app.logger.exception("The account status could not be changed.")
        return render_template("error.html"), 503
