# SecureLearn – Cloud Deployment Project

**Course:** CET 322 – Introduction to Cloud Computing
**Academic Year:** 2026/2027
**University:** Elsewedy University of Technology (SUTech)
**Track:** D – Cybersecurity

## Overview

SecureLearn is a cybersecurity-awareness quiz platform. Users browse awareness categories, answer multiple-choice and scenario-based questions, receive automatic scoring out of 100 with educational feedback, and review stored quiz attempts.

The project evaluates the same Flask + PostgreSQL service across four deployment models: Virtual Machine, Docker Containers, Kubernetes, and Hybrid Deployment. This repository branch documents the Stage 2 Docker workstream.

## Scope

The platform is an educational awareness and assessment application. It is not an operational threat-intelligence platform or SOC/SIEM system. See [docs/project-scope.md](docs/project-scope.md) and [docs/implementation-plan-full.md](docs/implementation-plan-full.md).

## Technology

Python, Flask, Gunicorn, PostgreSQL 16, Docker Engine, Docker Compose, Ubuntu and Git.

## Repository layout

- `app/` – Flask application and routes.
- `content/` – awareness modules and quiz-question content.
- `database/` – PostgreSQL schema and seed SQL.
- `deployment/docker/Dockerfile` – application image build.
- `docker-compose.yml` – Flask and PostgreSQL services, network and named volume.
- `scripts/import_awareness_content.py` – awareness content importer.
- `tests/` – unit, smoke, integration and seed-validation tests.
- `docs/` – architecture, scope, testing, measurements and handoff records.
- `evidence/stage-2-docker/` – Docker runtime, test and persistence evidence.
- `handoff/container-engineer/` – accepted application input package for the container workstream.

## Stage 2 – Docker topology

Docker Compose starts two independent services:

- `web`: Flask/Gunicorn, image tag `securelearn-web:stage2`, container port `5000`, published on host port `5000`.
- `db`: PostgreSQL 16, internal container port `5432`; it is not published to the host.

Both services join the Compose network `securelearn-net`. PostgreSQL stores its data in named volume `pgdata`, mounted at `/var/lib/postgresql/data`. The web service connects to the database using the service DNS name `db`, not `localhost`.

## Prerequisites

- Docker Engine installed and running.
- Docker Compose plugin available as `docker compose`.
- Git and OpenSSL.
- A shell able to run the commands below (Ubuntu Bash is used in the tested environment).

Verify:

```bash
docker --version
docker compose version
```

## Configure the local environment

Run these commands from the repository root. They create local secrets; do not commit `.env` or copy its values into documentation:

```bash
cd /path/to/securelearn-cloud-deployment
POSTGRES_PASSWORD="$(openssl rand -hex 24)"
SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
cat > .env <<EOF
POSTGRES_PASSWORD=$POSTGRES_PASSWORD
SECRET_KEY=$SECRET_KEY
APP_ENV=production
EOF
chmod 600 .env
```

The Compose file builds the web image using `deployment/docker/Dockerfile`. The PostgreSQL credentials are supplied at runtime from `.env`; no credential is baked into the application image.

Validate the resolved Compose configuration without printing secrets:

```bash
docker compose config --quiet
```

## Build and start

```bash
docker compose up -d --build
docker compose ps
docker compose logs --tail=50
```

Wait until both `web` and `db` show healthy status. The importer is intended for first-time content setup after the database is initialized. Run it once when setting up a fresh environment:

```bash
docker compose exec web python scripts/import_awareness_content.py
```

On the first start of an empty PostgreSQL volume, the official PostgreSQL image applies `database/schema.sql` and `database/seed.sql` from `/docker-entrypoint-initdb.d`. The application content importer is a separate step.

## Open and verify the application

Open [http://localhost:5000](http://localhost:5000) in a browser.

Health endpoint:

```bash
curl -i http://localhost:5000/health
docker compose exec db pg_isready -U securelearn_app -d securelearn_db
```

Expected application response when the database is connected:

```json
{"application":"ok","database":"connected"}
```

The HTTP status should be `200 OK`. The health endpoint reports a database connection failure as an unhealthy response.

Suggested user workflow: Home → Academy/categories → choose an awareness category → answer the quiz → review score and feedback → open History.

## Inspect the Docker resources

```bash
docker compose ps
docker image ls securelearn-web
docker image inspect securelearn-web:stage2
docker network ls
docker volume ls
```

The database service is reachable by hostname `db` from the `web` container. Do not use `localhost` in the container's `DATABASE_URL`.

## Run automated tests

Run the host-side tests from the repository root. The supplied virtual environment is optional; create one if needed and install the project requirements plus pytest according to the local environment policy.

```bash
python3 -m pytest tests/test_application_integrity.py tests/test_scoring.py -v
python3 tests/smoke_test.py
```

The integration smoke test is run inside the running web container:

```bash
WEB_ID="$(docker compose ps -q web)"
docker exec "$WEB_ID" mkdir -p /app/tests
docker cp tests/integration_smoke.py "$WEB_ID:/app/tests/integration_smoke.py"
docker compose exec web python /app/tests/integration_smoke.py
```

The detailed execution outputs are retained in [evidence/stage-2-docker/](evidence/stage-2-docker/README.md).

## Persistence verification

A normal restart should preserve PostgreSQL data:

```bash
docker compose restart
docker compose ps
curl -i http://localhost:5000/health
```

For the stronger database-container recreation check, recreate only the DB container and retain the named volume:

```bash
docker compose up -d --force-recreate db
docker compose ps
curl -i http://localhost:5000/health
```

Then verify that previously saved quiz attempts remain available in the application History view or by the documented database query.

**Important:** `docker compose down` removes containers and the Compose network but retains named volumes. Do not use `docker compose down -v` during a persistence demonstration; `-v` deletes the database volume and its data.

## Stop and clean up

```bash
docker compose stop       # stop services, keep containers and data
docker compose start      # start them again
docker compose down       # remove containers/network, keep named volume
```

## Runtime handoff to Kubernetes

The tested local contract is:

- Image tag: `securelearn-web:stage2`
- Image ID recorded in Stage 2 evidence: `sha256:b16e5da660c2d39f7930c742a561073dcd1de979cf7a7be54addfc6f03e48598`
- Container port: `5000`
- Startup: `gunicorn --bind 0.0.0.0:5000 "app:create_app()"`
- Runtime user: `appuser` (UID 10001)
- Required application variables: `DATABASE_URL`, `SECRET_KEY`, `APP_ENV`
- Health endpoint: `GET /health`
- Kubernetes must supply a database URL reachable from the Pod. For in-cluster PostgreSQL use its Kubernetes Service DNS name; do not reuse the Compose-only hostname `db` unless the Kubernetes Service is explicitly named `db`.

To load the locally built image into Minikube (run on the machine hosting the Minikube cluster):

```bash
minikube image load securelearn-web:stage2
```

Set the Deployment image to `securelearn-web:stage2` and `imagePullPolicy: IfNotPresent` when using the locally loaded image. Supply secrets through a Kubernetes Secret, not committed YAML literals. The dedicated receiver package and exact runtime contract are documented in [handoff/container-engineer/README.md](handoff/container-engineer/README.md).

## Current verification boundary

The recorded Stage 2 evidence includes the Docker build/runtime checks and persistence demonstrations captured in the evidence set. The 2026-12-06 Linux revalidation reran Compose configuration, service health, the HTTP health endpoint, PostgreSQL readiness, all 14 selected unit tests, the application smoke test, and the integration smoke test successfully. The seed-validation script has not been verified against a separate disposable database and is not claimed as passed. These results do not assert completion of the VM, Kubernetes or Hybrid deployment stages.

## Further documentation

- [Architecture](docs/architecture.md)
- [Implementation plan](docs/implementation-plan-full.md)
- [Testing plan](docs/testing.md)
- [Measurements](docs/measurements.md)
- [Handoff log](docs/handoff_log.md)
- [Stage 2 Docker evidence](evidence/stage-2-docker/README.md)
