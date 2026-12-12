# Application Developer Handoff — Stage 1

## Delivery status

**Application package:** implemented in the repository's `app/` path.
**Database assets:** `database/schema.sql` and `database/seed.sql`.
**Runtime contract:** Flask factory `app:create_app()`, Gunicorn bind `127.0.0.1:5000`, PostgreSQL on `127.0.0.1:5432`.
**Public entry point:** Nginx on VM port 80; the host browser must not access Flask port 5000 directly.

## Implemented application scope

- Eight awareness categories: Phishing, Password Security, MFA, Social Engineering, Safe Browsing, Malware/Ransomware Awareness, Data Privacy, and AI-related Scams.
- Multiple-choice questions and short scenario-based questions.
- Server-side validation of required answers and option indexes.
- Automatic integer percentage score out of 100.
- Correct/incorrect feedback, the submitted answer, correct answer, and explanation.
- Result summary: score, total, correct, and incorrect counts.
- PostgreSQL persistence and a previous-attempts page (latest 100 attempts).
- `/health` checks both Flask routing and PostgreSQL connectivity.
- Environment-based configuration; repository-root `.env` is supported for local development, while VM deployment uses a protected systemd environment file.
- CSRF form token and baseline security response headers.

## Repository map

```text
app/
  __init__.py
  db.py
  scoring.py
  routes/main.py
  templates/
  static/style.css
database/
  schema.sql
  seed.sql
deployment/vm/
  nginx.conf
  securelearn.service.example
  postgresql-setup.md
  ubuntu-setup.md
tests/
  test_scoring.py
  smoke_test.py
  integration_smoke.py
  validate_seed.py
```

## Configuration contract

Required environment variables:

- `DATABASE_URL`: PostgreSQL connection URI.
- `SECRET_KEY`: long random secret used to sign Flask sessions.
- `APP_ENV=production` on the VM; the application refuses to start in production if `SECRET_KEY` is missing.

Optional:

- `SESSION_COOKIE_SECURE=1` when deployed behind HTTPS.
- Local Flask development binds to `127.0.0.1:5000`; Stage 1 Gunicorn also binds to `127.0.0.1:5000` behind Nginx.

Use a private environment file on the VM. `.env.example` contains placeholders only. Do not commit `.env`, database passwords, or real secrets.

## Install, initialize and run

From the repository root:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/schema.sql
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/seed.sql
gunicorn --workers 2 --bind 127.0.0.1:5000 'app:create_app()'
```

For Windows local development, set the same environment variables in PowerShell or copy `.env.example` to `.env` and use `python -m flask --app app run --host 127.0.0.1 --port 5000`. Gunicorn is intended for the Linux VM.

## Endpoints

- `GET /`: category landing page.
- `GET /quiz`: questions and scenario prompts.
- `POST /submit`: validates, scores, and persists the attempt.
- `GET /results/<id>`: saved result and answer feedback.
- `GET /history`: latest stored attempts.
- `GET /health`: database-aware health status.

## Verification completed on the developer Windows workstation

The application package was integrated with the local PostgreSQL 19 server and exercised against the project database:

- PostgreSQL connectivity: passed.
- Fresh-schema creation and repeated seed loading: passed; 8 categories and 12 active questions (9 MCQ and 3 scenarios), with no empty categories, duplicates, or invalid correct-option indexes.
- Python compile check: passed.
- Unit tests: 6/6 passed, including the production-secret fail-closed check.
- `GET /health`, `GET /`, `GET /quiz`, and `GET /history`: HTTP 200.
- Valid quiz submission: HTTP 302 to the saved result.
- Stored result retrieval: HTTP 200.
- Attempt appears in previous-attempts list.
- Invalid CSRF token: HTTP 400.

These are local developer-workstation tests, not Ubuntu VM/Nginx acceptance.

## Remaining work owned by VM / integration workstreams

- Deploy this exact repository revision to Ubuntu Server in VirtualBox.
- Configure PostgreSQL, protected environment file, systemd and Nginx using `deployment/vm/`.
- Verify host-to-VM network access and host-browser access through Nginx.
- Execute full acceptance matrix, restart tests and capture screenshots/logs.
- Record VM resources and baseline measurements.
- Have another team member reproduce the deployment and record the decision.

## Known limitations

- The question bank is synthetic and introductory.
- Result history is a simple shared list, not a user-account system.
- No authentication, profiles, advanced analytics, charts, recommendations, threat-intelligence feed, IOC/SOC tooling, or network scanning are included.
- VM deployment and Nginx host-browser acceptance remain unverified until the VM workstream runs them.
