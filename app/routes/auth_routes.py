"""Sign-in, sign-out and the signed-in person's own password."""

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

from app import auth
from app.db import get_db_connection

auth_bp = Blueprint("auth", __name__)


@auth_bp.after_request
def _no_store(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


def _valid_csrf_token():
    supplied = request.form.get("_csrf_token", "")
    expected = session.get("_csrf_token", "")
    return bool(supplied and expected and hmac.compare_digest(supplied, expected))


def _csrf_rejected():
    return "Invalid or expired form token. Reload the page and try again.", 400


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if auth.current_user() is not None:
        return redirect(auth.safe_next(request.args.get("next")))

    error = None
    status = 200
    if request.method == "POST":
        if not _valid_csrf_token():
            return _csrf_rejected()
        try:
            user, error = auth.authenticate(
                request.form.get("username", ""), request.form.get("password", "")
            )
        except Exception:
            current_app.logger.exception("Sign-in could not be completed.")
            return render_template("error.html"), 503
        if user is not None:
            auth.sign_in(user)
            flash(
                f"Signed in as {user['display_name'] or user['username']}.", "success"
            )
            if auth.demo_password_still_in_use(user):
                flash(
                    "This account still uses the demo password from the delivery report. "
                    "Change it now on the account page.",
                    "error",
                )
            destination = auth.safe_next(request.form.get("next"))
            if user["role"] == "admin" and destination == url_for("main.index"):
                destination = url_for("admin.dashboard")
            return redirect(destination)
        status = 401

    return render_template(
        "auth_login.html",
        error=error,
        next_url=auth.safe_next(request.args.get("next")),
    ), status


@auth_bp.post("/logout")
def logout():
    if not _valid_csrf_token():
        return _csrf_rejected()
    auth.sign_out()
    session["_csrf_token"] = __import__("secrets").token_urlsafe(32)
    flash("Signed out.", "success")
    return redirect(url_for("main.index"))


@auth_bp.route("/account/password", methods=["GET", "POST"])
@auth.login_required
def change_password():
    user = auth.current_user()
    errors = []
    if request.method == "POST":
        if not _valid_csrf_token():
            return _csrf_rejected()
        current = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirmation = request.form.get("confirm_password", "")
        try:
            with get_db_connection() as conn, conn.cursor() as cur:
                cur.execute(
                    "SELECT password_hash FROM users WHERE id = %s", (user["id"],)
                )
                row = cur.fetchone()
                if row is None or not auth.verify_password(
                    row["password_hash"], current
                ):
                    errors.append("Your current password is not correct.")
                problem = auth.password_problem(new_password)
                if problem:
                    errors.append(problem)
                if new_password and new_password != confirmation:
                    errors.append("The two new passwords do not match.")
                if new_password and current and new_password == current:
                    errors.append("Choose a password different from the current one.")
                if not errors:
                    cur.execute(
                        """UPDATE users SET password_hash = %s,
                        password_changed_at = CURRENT_TIMESTAMP, failed_attempts = 0,
                        locked_until = NULL WHERE id = %s""",
                        (auth.hash_password(new_password), user["id"]),
                    )
            if not errors:
                flash("Password changed.", "success")
                return redirect(url_for("auth.change_password"))
        except Exception:
            current_app.logger.exception("The password could not be changed.")
            return render_template("error.html"), 503
        return render_template("auth_password.html", errors=errors), 400
    return render_template("auth_password.html", errors=[])


@auth_bp.get("/account")
@auth.login_required
def account():
    return redirect(url_for("auth.change_password"))
