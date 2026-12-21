# SecureLearn

SecureLearn is a Flask-based learning management system for cybersecurity awareness. Students access structured courses, study lessons, complete quizzes, and track their progress. Administrators manage courses, lessons, quizzes, the question bank, users, and learning activity.

## Technology

- Python 3.12+
- Flask 3.1
- PostgreSQL 17 in Docker and Stage 3 Kubernetes; PostgreSQL 18.6 on the Linux VM
- psycopg 3
- Jinja2, HTML, CSS, and vanilla JavaScript
- Gunicorn
- Docker Compose

## Project structure

- `app/` — application factory, authentication, business logic, routes, templates, and static assets.
- `content/` — source learning content and question data.
- `database/` — base schema, seed data, and ordered SQL migrations.
- `deployment/` — Docker, VM, Kubernetes, and hybrid deployment assets.
- `docs/` — architecture, scope, operational guidance, and project decisions.
- `evidence/` — captured deployment and verification evidence.
- `scripts/` — database migration, account management, and content import utilities.
- `tests/` — unit, integration, migration, and content validation tests.

## Local development

Create and activate a virtual environment, then install the runtime dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a local `.env` from `.env.example`. Set a strong, unique `SECRET_KEY` and database credentials. Never commit or share the real `.env` file.

For local execution, provide a reachable PostgreSQL database through `DATABASE_URL`, then apply migrations:

```powershell
python scripts/migrate.py
```

## Docker deployment

The supported Compose configuration is `deployment/docker/compose.yaml`. Run commands from the repository root:

```powershell
docker compose --env-file .env -f deployment/docker/compose.yaml config -q
docker compose --env-file .env -f deployment/docker/compose.yaml up -d --build
docker compose --env-file .env -f deployment/docker/compose.yaml ps
```

The application is exposed on `127.0.0.1:5000` by default. Check `http://127.0.0.1:5000/health` for application and database readiness.

PostgreSQL data is stored in the `securelearn_pgdata` named volume. A normal `down` keeps the volume; `down -v` deletes it. Back up the database before destructive maintenance.

See [Docker deployment](deployment/docker/README.md) for environment setup, persistence, and operational notes.

## Tests and quality checks

Install the development tools and run the quality checks:

```powershell
python -m pip install -r requirements-dev.txt
python -m ruff check app scripts tests
python -m ruff format --check app scripts tests
python -m compileall -q app scripts tests
python -m pytest -q
```

Database-backed integration tests require a disposable PostgreSQL database. See [Testing](docs/testing.md) before running them.

## Learning progress rules

- A lesson is completed when the learner marks it complete.
- A quiz is completed only after the learner reaches its passing score.
- Failed attempts remain in the result history but do not complete the quiz.
- Course progress is based on required published lessons and quizzes.

## Linux VM deployment (primary environment)

The authoritative deployment and integration environment is the Ubuntu Linux VM. Windows is used as a host-side browser and secondary test environment. The VM service is exposed through Nginx; the service environment is configured in `/etc/securelearn/securelearn.env` and must never be committed.

See [VM repair and verification](docs/repair-execution-status-2026-12-20.md) and [Stage 4 Hybrid runbook](deployment/hybrid/README.md). Four-model measurement evidence is in [MEAS-2026-12-21](evidence/measurements/MEAS-2026-12-21-four-model-runtime-snapshot.md), with the [controlled VM follow-up](evidence/measurements/MEAS-2026-12-21-vm-controlled-follow-up.md) documenting the 0.066 s four-worker time-to-first-health and 0.860 s service Stop/Start recovery observations. The Hybrid overlay is deployed in namespace securelearn-hybrid; both application replicas connect to PostgreSQL on the VM, and new-quiz persistence after recreation of both Pods is verified in HYB-07.

## Documentation

- [Documentation index](docs/index.md)
- [Technical report draft](docs/submission/technical-report-draft.md)
- [Presentation outline](docs/submission/presentation-outline.md)
- [Backup video script](docs/submission/backup-video-script.md)
- [Contribution statement template](docs/submission/contribution-statement-template.md)
- [Repair execution status](docs/repair-execution-status-2026-12-20.md)
- [Repair-session evidence](evidence/repair-session/)
- [Architecture](docs/architecture.md)
- [Project scope](docs/project-scope.md)
- [Testing](docs/testing.md)
- [Docker deployment](deployment/docker/README.md)
- [Architecture decisions](docs/adr/README.md)
