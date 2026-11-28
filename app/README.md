# Application Workstream

## Ownership and scope

The Application Developer owns the single Flask application, question categories, MCQ/scenario content, automatic scoring, feedback, result summaries, PostgreSQL schema/seed data, runtime configuration and local application tests.

## Entry points

- Flask application factory: `app:create_app()`
- Database helper: `app/db.py`
- Scoring logic: `app/scoring.py`
- HTTP routes: `app/routes/main.py`
- Templates: `app/templates/`
- Stylesheet: `app/static/style.css`

## Application routes

- `GET /` — topic/category landing page.
- `GET /quiz` — categorized questions and scenario prompts.
- `POST /submit` — answer validation, score calculation and persistence.
- `GET /results/<id>` — stored result and answer explanations.
- `GET /history` — latest 100 stored attempts.
- `GET /health` — Flask and PostgreSQL health.

## Database contract

The application reads `DATABASE_URL` and `SECRET_KEY` from its environment. Apply `database/schema.sql` and `database/seed.sql` from the repository root. Never place real credentials in source files.

## Run

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
gunicorn --workers 2 --bind 127.0.0.1:5000 'app:create_app()'
```

For Windows local development, use `python -m flask --app app run --host 127.0.0.1 --port 5000`.

See [../docs/application-handoff.md](../docs/application-handoff.md) for the complete VM handoff contract.
