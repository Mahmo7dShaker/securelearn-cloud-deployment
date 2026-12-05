# Application Workstream

## Ownership and scope

The Application Developer owns the single Flask application, question categories, MCQ/scenario content, automatic scoring, feedback, result summaries, PostgreSQL schema/seed data, runtime configuration, and local application tests.

## Entry points

- Flask application factory: app:create_app()
- Database helper: app/db.py
- Scoring logic: app/scoring.py
- HTTP routes: app/routes/main.py
- Templates: app/templates/
- Stylesheet: app/static/style.css
- Content: content/
- Importer: scripts/import_awareness_content.py

## Application routes

- GET / — landing page.
- GET /academy — searchable/filterable learning modules.
- GET /academy/<id> — module details.
- GET /quiz — quiz topic selection.
- GET /quiz?category=<slug> — selected topic quiz.
- POST /submit — answer validation, score calculation, and persistence.
- GET /results/<id> — stored result and answer explanations.
- GET /history — latest 100 stored attempts.
- GET /health — Flask and PostgreSQL health.
- GET /dashboard — compatibility redirect to /history.

## Database contract

The application reads DATABASE_URL and SECRET_KEY from its environment. Apply database/schema.sql and database/seed.sql from the repository root, then run scripts/import_awareness_content.py to activate the current content set. Never place real credentials in source files.

## Run

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
gunicorn --workers 2 --bind 127.0.0.1:5000 'app:create_app()'
```

For Windows local development, use:

```powershell
python -m flask --app app run --host 127.0.0.1 --port 5000
```

See ../docs/application-handoff.md for the complete application-to-VM handoff contract.
