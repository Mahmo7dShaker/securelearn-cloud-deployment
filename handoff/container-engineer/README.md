# SecureLearn – Stage 2 to Stage 3 Handoff

**Sender:** Container Engineer workstream
**Receiver:** Amr – Kubernetes Engineer
**Date:** 2026-12-06
**Source branch:** `stage2-docker`

## 1. Delivered application image

- **Image tag:** `securelearn-web:stage2`
- **Observed image ID in the Stage 2 Linux Docker Engine:** `sha256:b16e5da660c2d39f7930c742a561073dcd1de979cf7a7be54addfc6f03e48598`
- **Dockerfile:** `deployment/docker/Dockerfile`
- **Base image:** `python:3.12-slim`
- **Container port:** `5000/tcp`
- **Startup command:** `gunicorn --bind 0.0.0.0:5000 "app:create_app()"`
- **Runtime user:** `appuser` (UID 10001; non-root).
- **Health endpoint:** `GET /health`.
- **Image healthcheck:** Python urllib request to `http://127.0.0.1:5000/health`, interval 15 seconds, timeout 5 seconds, 5 retries.

The image ID is local to the Docker Engine where it was built. The tag is the portable handoff identifier; the receiving engineer must load or rebuild it on the Minikube host and record the digest observed there. No registry push or Docker Hub publication is claimed.

## 2. Required environment contract

The Flask process requires these runtime variables:

| Variable | Purpose | Kubernetes handling |
|---|---|---|
| `DATABASE_URL` | PostgreSQL connection string | Point to the PostgreSQL Kubernetes Service; keep credential material in Secret |
| `SECRET_KEY` | Flask signing/session secret | Kubernetes Secret |
| `APP_ENV` | Runtime mode; use `production` | Set to `production` |

For the Compose deployment the DB URL used service DNS `db:5432`. That hostname is Compose-specific and must not be copied blindly into Kubernetes. Point `DATABASE_URL` to the PostgreSQL Kubernetes Service DNS name in the Stage 3 namespace.

Never bake credentials into the image, commit real values, or place secret literals in manifests.

## 3. Load the image into Minikube

Run on the machine where the Minikube cluster is running:

```bash
docker image inspect securelearn-web:stage2 --format '{{.Id}}'
minikube status
minikube image load securelearn-web:stage2
```

If the image tag is not present in that machine's Docker Engine, build from the repository root first:

```bash
docker build -f deployment/docker/Dockerfile -t securelearn-web:stage2 .
minikube image load securelearn-web:stage2
```

For a Deployment using this locally loaded tag:

```yaml
image: securelearn-web:stage2
imagePullPolicy: IfNotPresent
```

Record the image ID/digest on the receiving host after loading/building.

## 4. Kubernetes probe guidance

The container exposes port 5000. Use HTTP path `/health` on port 5000 for readiness/liveness checks after PostgreSQL Service and credentials are configured. This endpoint checks application and database availability: it returns HTTP 200 with `{"application":"ok","database":"connected"}` when connected and an unhealthy response when the database connection fails. Configure timing to allow PostgreSQL to become ready before declaring the web Pod ready.

## 5. Stage 2 validation evidence

Evidence is in `evidence/stage-2-docker/`:

- `23-final-compose-ps.txt` – both Compose services healthy.
- `24-final-health.txt` – HTTP 200, DB connected.
- `25-postgres-ready.txt` – PostgreSQL readiness.
- `26-image-runtime-contract.txt` – image ID, runtime user, exposed port and healthcheck.
- `27-unit-tests.txt` – 14/14 unit tests passed.
- `28-smoke-test.txt` – smoke test passed.
- `29-integration-test.txt` – integration test passed, including route, quiz submission, persistence and security validation.
- 2026-12-06 revalidation confirmed Compose config, healthy services, HTTP health, PostgreSQL readiness, 14 unit tests, application smoke test and integration smoke test. The production image does not bundle pytest or the `tests/` directory; unit and smoke tests run from the repository environment.
- Earlier numbered artifacts document network, named volume, restart persistence and database-container recreation persistence.

## 6. Receiver acceptance checklist

The Kubernetes Engineer should verify and record:

1. The image can be loaded into Minikube and the expected image digest is recorded.
2. A Pod starts successfully with a non-root runtime user.
3. `DATABASE_URL` points to the PostgreSQL Kubernetes Service, not the Compose-only DNS name.
4. `SECRET_KEY` is injected through a Kubernetes Secret and `APP_ENV=production`.
5. `/health` returns HTTP 200 after database connectivity is established.
6. The application is exposed through the Stage 3 Service and the awareness quiz workflow works.
7. The two-replica, self-healing and scaling criteria are demonstrated by the Kubernetes workstream.

**Handoff status:** Delivered for technical implementation; receiver acceptance is pending. This document does not claim that Stage 3 is deployed or accepted.
