# Application Workstream Handoff — SecureLearn

## Delivery boundary

This handoff covers the application package only. It does not include Ubuntu, VirtualBox, Nginx, VM provisioning, Docker, Kubernetes, or Hybrid deployment acceptance. Those are separate deployment workstreams with their own stages and evidence gates.

**Application stack:** Flask, PostgreSQL, psycopg, server-rendered Jinja templates, CSS, and vanilla JavaScript.
**Entry point:** `app:create_app()`.
**Configuration:** `DATABASE_URL`, `SECRET_KEY`, and `APP_ENV` via protected environment configuration. Commit only `.env.example`; never commit `.env` or secrets.

## Delivered application scope

- Security Academy with 15 structured learning modules.
- Quiz topic selection across 10 available categories.
- 32 questions: 18 direct knowledge MCQs and 14 scenario-style questions.
- Server-side validation and scoring out of 100.
- Correct/incorrect feedback, correct answers, and explanations.
- Anonymous saved attempts and retrieval of the latest 100 results.
- Immutable per-attempt question/answer snapshots.
- Application security controls: CSRF validation, signed time-limited quiz snapshots, strict field/type validation, duplicate/unexpected field rejection, and parameterized SQL.

Five Academy modules are learning-only because the current bank does not contain corresponding quiz questions: Software Updates, Removable Media, Remote Work, Cloud Security, and AI Scams.

## Main routes

- `GET /` — application home.
- `GET /academy` and `GET /academy/<id>` — learning modules.
- `GET /quiz` and `GET /quiz?category=<slug>` — topic selection and quiz.
- `POST /submit` — validation, scoring, and persistence.
- `GET /results/<id>` — stored result review.
- `GET /history` — recent anonymous attempts.
- `GET /health` — application/database health check.
- `GET /dashboard` — legacy redirect to `/history`.

## Database setup and content import

Run the schema, seed, and importer only against the intended application database:

```bash
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/schema.sql
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/seed.sql
python scripts/import_awareness_content.py
```

The importer validates the source JSON, upserts the 15 modules and 32 approved questions across 10 categories, and deactivates old demo questions without deleting historical attempt records. Verify `DATABASE_URL` before running it; do not use the primary database for disposable tests.

## Local run and test

```bash
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# Set DATABASE_URL, SECRET_KEY and APP_ENV in the process environment
# or copy .env.example to .env and replace its placeholders.
# Production must set APP_ENV=production and a strong SECRET_KEY.
gunicorn --bind 0.0.0.0:5000 "app:create_app()"
```

Gunicorn listens on TCP port **5000**. The health endpoint is `GET /health`:
- HTTP 200 with `{"application":"ok","database":"connected"}` only after `SELECT 1` succeeds.
- HTTP 503 with `{"application":"ok","database":"unavailable"}` when the database connection or query fails.

Required environment variables:
- `DATABASE_URL`: PostgreSQL connection URI, e.g. `postgresql://securelearn_app:<password>@127.0.0.1:5432/securelearn_db`.
- `SECRET_KEY`: long, random, private signing key; mandatory when `APP_ENV=production`.
- `APP_ENV`: `development` or `production` (defaults to `development`).

```bash
python -m compileall -q app scripts tests
node --check app/static/academy.js
python -m unittest discover -s tests -v
```

PostgreSQL integration and seed-validation scripts require explicitly configured disposable test databases. They must not be run against production or the primary database.

## Verification state

Latest Linux receiver verification (2026-12-05, PR head `99a57562870b17fb761594d8dd05da5eaabef0b1`):
- Unit/integrity suite: **14/14 passed**.
- PostgreSQL 18.6 schema/seed validation: passed in an isolated schema, including additive migration, legacy-attempt preservation, and repeated-run idempotence.
- Content importer: **15 modules, 32 active questions, 18 MCQ, 14 scenarios, 10 categories**.
- PostgreSQL-backed application integration: passed across health, home, Academy, module, quiz, result persistence, history, and invalid-submission checks.
- HTTP smoke script: PASS for live health, home, category quiz, scenario content, and history routes (the script targets a category quiz because the quiz landing page is a topic selector and does not issue a signed quiz token).
- Gunicorn factory startup on `0.0.0.0:5000`: passed; live `/health` returned HTTP 200 with database connected.
- `/health` HTTP 503 behavior: covered by the database-unavailable unit test; the earlier isolated receiver check also exercised unavailable-database behavior.
- Python compile, JavaScript syntax, and `git diff --check`: passed.

The repository's TEST_RESULTS.md records additional previously performed disposable PostgreSQL, responsive, keyboard, and automated axe checks. Full manual WCAG 2.2 AA and verified screen-reader acceptance remain open.

## Explicitly not part of this handoff

No VM, Ubuntu, Nginx, Docker, Kubernetes, Hybrid deployment, deployment measurement, or deployment acceptance is claimed. This package is ready for application review only; receiver acceptance remains Pending until the recipient reproduces the checks and records the decision.
