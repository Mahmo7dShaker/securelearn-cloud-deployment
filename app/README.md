# Application

This directory contains the SecureLearn Flask application.

## Responsibilities

- Authentication and session security.
- Student course catalogue and learning progress.
- Lesson and quiz delivery.
- Quiz scoring and result history.
- Administrative course, lesson, quiz, question-bank, and user management.
- Health checks and database access.

## Structure

- `__init__.py` — Flask application factory and shared request hooks.
- `routes/` — HTTP routes grouped by application area.
- `auth.py` — authentication and authorization helpers.
- `db.py` — PostgreSQL connection management.
- `quizzes.py`, `scoring.py` — quiz selection and scoring logic.
- `templates/` — Jinja templates.
- `static/` — CSS and browser-side JavaScript.

Keep request handling in route modules and move reusable business rules into focused application modules. Do not add deployment-specific secrets or local environment files here.
