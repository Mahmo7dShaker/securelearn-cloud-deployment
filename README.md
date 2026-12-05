# SecureLearn — Cybersecurity Awareness and Cloud Deployment

## Overview

SecureLearn is a cybersecurity-awareness web application backed by PostgreSQL. It combines a Security Academy with 15 learning modules, topic-based quizzes, server-side scoring, educational answer explanations, and anonymous saved results.

This repository also contains separate deployment workstreams. This README describes the application package only; infrastructure setup and deployment acceptance are tracked independently.

## Application workflow

1. Browse the Security Academy and its 15 awareness modules.
2. Open Quiz Center and select one of the 10 available quiz topics.
3. Answer the short topic quiz (currently 3–4 questions per category).
4. Submit answers for server-side validation and scoring out of 100.
5. Review correct/incorrect answers, the correct answer, and its explanation.
6. Revisit the latest 100 anonymous attempts from Saved Results.

The question bank contains 32 questions: 14 scenario-style questions and 18 direct knowledge MCQs. A category quiz displays only the selected topic rather than all questions in one long form.

## Components

- **Web application:** Python, Flask, Jinja templates, HTML, CSS, and vanilla JavaScript for Academy search/filter.
- **Data store:** PostgreSQL, accessed with psycopg.

## Routes

- / — landing page.
- /academy — searchable/filterable learning modules.
- /academy/<module_id> — module detail.
- /quiz — quiz topic selection.
- /quiz?category=<slug> — short quiz for one topic.
- /submit — server-side validation, scoring, and persistence.
- /results/<id> — saved score summary and answer review.
- /history — latest 100 anonymous attempts.
- /dashboard — legacy URL redirect to /history.
- /health — application and database connectivity check.

## Local setup

Requirements: Python 3.10+ and PostgreSQL 14+.

1. Create a PostgreSQL role and database in your local development/test environment using your approved PostgreSQL administration procedure.
2. Copy .env.example to .env; set a private SECRET_KEY and DATABASE_URL.
3. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Ubuntu/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

4. Initialize the database and import awareness content:

```bash
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/schema.sql
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/seed.sql
python scripts/import_awareness_content.py
```

Run the content importer only against the intended database. It activates the 32 approved awareness questions and deactivates old demonstration questions without deleting historical records.

5. Start the app:

```bash
python -m flask --app app run --host 127.0.0.1 --port 5000
```

Open http://127.0.0.1:5000/. Health endpoint: /health.

Production process managers and reverse-proxy configuration are deployment concerns and are intentionally excluded from this application-only handoff.

## Verification

```bash
python -m unittest discover -s tests -v
# Use only a disposable database:
python tests/integration_smoke.py
# Uses SEED_TEST_DATABASE_URL to create/drop an isolated temporary schema:
python tests/validate_seed.py
```

Use a disposable test database for integration and seed-validation commands. Do not point validation scripts at a primary or production database.

## Scope boundaries

SecureLearn is an educational awareness quiz, not an operational threat-intelligence or SOC platform. It does not ingest threat feeds, investigate IOCs, correlate alerts, prioritize vulnerabilities, integrate MITRE ATT&CK, perform scanning, or provide user authentication/profiles.

Quiz attempts are anonymous. Saved Results is shared by users of the same demonstration instance; it is not a private personal dashboard. Do not submit personal data.

## Content attribution and review

The original awareness modules and question bank were adapted from:
https://github.com/Ksnaik1702/Cybersecurity-Awareness-Threat-Intelligence-Dashboard

The project team reports that a contributor gave permission to use the material. The inspected source repository did not expose a root LICENSE file, so the project retains attribution and the separate permission record rather than claiming an open-source license.

Selected question wording was clarified against official NIST/CISA guidance. See docs/awareness-content-sources.md.

## Deployment boundary`r`n`r`nNo VM, Ubuntu, Nginx, Docker, Kubernetes, or Hybrid deployment acceptance is claimed by the application README. See the project documentation for the separately owned deployment workstreams.

## Secrets and data

Never commit .env, database passwords, production secret keys, or local logs. Commit only .env.example. Use synthetic test records only. The application does not request a participant name or other identity fields.
