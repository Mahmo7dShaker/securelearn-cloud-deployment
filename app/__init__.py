"""SecureLearn Flask application factory."""

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, session

# Load repository-root .env for local development; process/systemd variables win.
# Set SECURELEARN_DISABLE_DOTENV=1 for isolated tests and externally managed environments.
if os.environ.get("SECURELEARN_DISABLE_DOTENV", "").strip() != "1":
    load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)


def create_app(test_config=None):
    app_env = os.environ.get("APP_ENV", "development").strip().lower()
    secret_key = os.environ.get("SECRET_KEY")
    if app_env == "production" and not secret_key:
        raise RuntimeError("SECRET_KEY must be set when APP_ENV=production.")

    app = Flask(__name__, instance_relative_config=False)
    app.config.from_mapping(
        SECRET_KEY=secret_key or secrets.token_urlsafe(32),
        APP_ENV=app_env,
        DATABASE_URL=os.environ.get(
            "DATABASE_URL",
            "postgresql://securelearn_app:CHANGE_ME@127.0.0.1:5432/securelearn_db",
        ),
        MAX_CONTENT_LENGTH=64 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "0") == "1",
    )
    if test_config:
        app.config.update(test_config)

    from app import auth
    from app.routes.admin import admin_bp
    from app.routes.admin_backups import admin_backups_bp
    from app.routes.admin_quizzes import admin_quizzes_bp
    from app.routes.admin_users import admin_users_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.main import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(admin_quizzes_bp)
    app.register_blueprint(admin_backups_bp)
    app.register_blueprint(admin_users_bp)

    app.before_request(auth.load_current_user)

    @app.context_processor
    def inject_security_helpers():
        def csrf_token():
            token = session.get("_csrf_token")
            if token is None:
                token = secrets.token_urlsafe(32)
                session["_csrf_token"] = token
            return token

        return {
            "csrf_token": csrf_token,
            "current_user": auth.current_user(),
            "demo_password_still_in_use": auth.demo_password_still_in_use(
                auth.current_user()
            ),
        }

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin"
        )
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; img-src 'self' data:; "
            "form-action 'self'; frame-ancestors 'none'; base-uri 'self'",
        )
        return response

    return app


app = create_app()
