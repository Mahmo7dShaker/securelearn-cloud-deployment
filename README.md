# SecureLearn - Cybersecurity Awareness Application and Cloud Deployment

## Overview
SecureLearn is a cybersecurity-awareness application built with Flask and PostgreSQL. It provides a Security Academy, topic-based quizzes, server-side scoring, educational feedback, and anonymous saved results.

## Stage 1 - Application (application-only)
- 15 Academy modules.
- 32 quiz questions across 10 categories: 18 MCQ and 14 scenario-style questions.
- Topic-based quizzes, server-side validation and score out of 100.
- Result review with immutable question/answer snapshots.
- PostgreSQL schema/seed, content importer, and application security checks.

**Stage 1 explicitly excludes** Ubuntu/VM provisioning, Nginx deployment, Docker, Kubernetes and Hybrid integration.

## Application stack and routes
- Backend: Python, Flask, psycopg.
- Frontend: Jinja templates, HTML/CSS and vanilla JavaScript.
- Data store: PostgreSQL.
- Routes: `/`, `/academy`, `/academy/<module_id>`, `/quiz`, `/quiz-category=<slug>`, `/submit`, `/results/<id>`, `/history`, `/health`; `/dashboard` redirects to `/history`.

## Local development setup
Requirements: Python 3.10+ and a local/disposable PostgreSQL database.

1. Create a PostgreSQL role/database in your local development/test environment.
2. Copy `.env.example` to `.env`; configure `SECRET_KEY` and `DATABASE_URL`. Never commit `.env`.
3. Create and activate a virtual environment, then install dependencies:

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

4. Apply schema, seed and content importer to the intended database:

```bash
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/schema.sql
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/seed.sql
python scripts/import_awareness_content.py
```

5. Start the local application:

```bash
python -m flask --app app run --host 127.0.0.1 --port 5000
```

The importer changes the active content bank. Verify `DATABASE_URL` carefully and never use a production/primary database for disposable tests.

## Verification

```bash
python -m compileall -q app scripts tests
node --check app/static/academy.js
python -m unittest discover -s tests -v
```

PostgreSQL integration and seed validation scripts require explicitly configured disposable databases. See `TEST_RESULTS.md` and `docs/testing.md`.

## Deployment roadmap

| Stage | Scope | Current status |
|---|---|---|
| Stage 1 | Application development and local verification only | Implemented and locally tested; receiver acceptance pending PR review |
| Stage 2 | Flask + PostgreSQL Docker containers and persistent volume | Planned; configuration requires implementation and runtime testing |
| Stage 3 | Minikube/Kubernetes Flask replicas, Service, in-cluster PostgreSQL, self-healing and scaling | Planned; manifests require implementation and testing |
| Stage 4 | Kubernetes-hosted Flask connected to the Hybrid VM PostgreSQL database | Planned; cross-environment integration and persistence acceptance not evidenced |

**Hybrid VM prerequisite:** Stage 4 requires a separately prepared Ubuntu/PostgreSQL VM. This is a VM database foundation workstream, not Stage 1. See `docs/stages/vm-foundation.md`.

## Scope and security
SecureLearn is an educational awareness application, not an operational threat-intelligence or SOC platform. It does not ingest threat feeds, investigate IOCs, correlate alerts, prioritize vulnerabilities, integrate MITRE ATT&CK, perform scanning, or provide user authentication/profiles.

Quiz attempts are anonymous and shared on the demonstration instance. Do not submit personal data. Never commit `.env`, database passwords, secret keys, tokens, private keys, or local logs. Commit only `.env.example`.

## Documentation and content attribution
See `docs/index.md` for architecture, scope, stage plans, traceability, test evidence and handoffs.

The awareness content is adapted from:
https://github.com/Ksnaik1702/Cybersecurity-Awareness-Threat-Intelligence-Dashboard

The project team reports contributor permission. The inspected source repository did not expose a root LICENSE file; attribution and the separate permission record are retained. See `docs/awareness-content-sources.md`.
