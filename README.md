# SecureLearn — Cloud Deployment Project

**Course:** CET 322 – Introduction to Cloud Computing  
**Academic Year:** 2026/2027  
**University:** Elsewedy University of Technology (SUTech)

## Overview

SecureLearn is a small cybersecurity-awareness and assessment application. It presents categorized multiple-choice and short scenario-based questions, scores a submitted attempt out of 100, explains correct answers, and stores results in PostgreSQL.

## Project objective

Deploy and evaluate the same Flask + PostgreSQL service using four deployment models:

1. Stage 1 — Ubuntu Server VM (VirtualBox), Nginx, Flask and PostgreSQL.
2. Stage 2 — Docker containers.
3. Stage 3 — Kubernetes.
4. Stage 4 — Hybrid deployment.

## Repository layout

- `app/` — Flask application factory, routes, database access, templates and CSS.
- `database/` — PostgreSQL schema/migration and synthetic seed data.
- `deployment/vm/` — Stage 1 Ubuntu, PostgreSQL, Nginx and systemd examples.
- `deployment/docker/` — Stage 2 container configuration.
- `deployment/kubernetes/` — Stage 3 manifests.
- `deployment/hybrid/` — Stage 4 configuration and architecture.
- `docs/` — scope, architecture, plans, application handoff and testing.
- `tests/` — scoring unit tests and HTTP smoke test.
- `evidence/` — stage-specific test notes, logs and screenshots.

## Application quick start (local development)

Requirements: Python 3.10+ and PostgreSQL 14+ (Stage 1 VM uses PostgreSQL on the same VM).

1. Create a PostgreSQL role and database using [deployment/vm/postgresql-setup.md](deployment/vm/postgresql-setup.md).
2. Copy `.env.example` to `.env` and set a private `SECRET_KEY` and `DATABASE_URL`.
3. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Ubuntu/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

4. Apply the database scripts from the repository root:

```bash
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/schema.sql
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/seed.sql
```

5. Start Flask for local development:

```bash
# Configure DATABASE_URL and SECRET_KEY in the shell first.
python -m flask --app app run --host 127.0.0.1 --port 5000
```

Open `http://127.0.0.1:5000/`. The health endpoint is `/health`.

For Stage 1 deployment, run Gunicorn bound only to loopback and expose the app through Nginx:

```bash
gunicorn --workers 2 --bind 127.0.0.1:5000 'app:create_app()'
```

See [docs/application-handoff.md](docs/application-handoff.md) and [deployment/vm/ubuntu-setup.md](deployment/vm/ubuntu-setup.md) for the full handoff and VM procedure.

## Verification

```bash
python -m unittest discover -s tests -v
python tests/smoke_test.py http://127.0.0.1:5000
# Optional: validate schema/seed using a dedicated disposable PostgreSQL database.
# Set SEED_TEST_DATABASE_URL before running:
python tests/validate_seed.py
```

The HTTP smoke test expects a running application and a reachable PostgreSQL database. Store actual VM acceptance evidence under `evidence/stage-1-vm/`.

## Scope boundaries

This is an educational awareness and quiz service, not an operational threat-intelligence or SOC platform. Authentication, user profiles, IOC analysis, SIEM/SOC workflows, scanning, advanced analytics, charts and recommendation engines are out of scope. See [docs/project-scope.md](docs/project-scope.md).

## Secrets

Never commit `.env`, real database passwords, production secret keys, or local runtime logs. Commit `.env.example` only.
