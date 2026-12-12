# Stage 2 — Final Docker Acceptance (main)

**Date:** 2026-12-12  
**Decision:** **Accepted — Docker runtime and local image handoff verified.**  
**Source branch / commit:** `main` / `caf6dac7e7157a2f203866efe3ca1437b1ac2a6c`  
**Compose file:** `deployment/docker/compose.yaml`

## Test environment

- Windows host with Docker Desktop 29.8.1 / Docker Engine 29.8.1.
- Docker Compose v5.5.1; Linux image platform `linux/amd64`.
- The test source was created from a clean `git archive main`; the source commit and `scripts/migrate.py` blob were checked against local `main`.
- The ordinary Windows checkout was on `remediation/v1.0-20261212` and contained unrelated local modifications. Those files were not included in the test build and were not modified by this acceptance run.
- The checkout had no `.env`. Compose validation and the isolated test stack used a temporary environment file with newly generated disposable credentials. No secret values were recorded or committed.
- A dedicated Compose project, network, named volume, and host port 5517 were used. Existing containers and volumes were not reused.

## Build and runtime results

| Check | Result |
|---|---|
| `docker compose config -q` with required variables | PASS |
| Build from the committed Dockerfile and clean main source | PASS |
| Configured database image `postgres:17-alpine` | PASS |
| PostgreSQL server version | 17.12 |
| PostgreSQL container health | healthy |
| Application container health | healthy |
| Application `GET /health` | HTTP 200; application OK, database connected |
| Homepage `GET /` | HTTP 200 |
| Guest `GET /my-learning` | HTTP 302 to authentication |
| Applied migration ledger rows | 14 |
| Application runtime user | `appuser` (non-root) |

## Persistence verification

A test-only marker `stage2-main-caf6dac` was inserted into the disposable PostgreSQL database.

1. The PostgreSQL container was force-recreated. Its container ID changed, the container returned to healthy, and the marker remained present in the named volume.
2. The application container was force-recreated. Its container ID changed, the application returned to healthy, `/health` remained HTTP 200, the homepage remained HTTP 200, and the database marker remained present.

**Result:** database persistence passed across both database-container and application-container recreation.

## Final application image

- Tag: `securelearn-web:stage2-main-caf6dac-acceptance-20261212`
- Image ID: `sha256:a24d8ea6279917f172535afffdf746e90f71f2df77027da9e9ed01bd283c5055`
- Local image digest: `sha256:a24d8ea6279917f172535afffdf746e90f71f2df77027da9e9ed01bd283c5055`
- Platform: `linux/amd64`
- Runtime user: `appuser`
- Image size: 208,893,322 bytes

## Local image handoff artifact

The image was exported with `docker save` to:

`Downloads/SecureLearn-Stage2-Handoff-20261212/securelearn-web-stage2-main-caf6dac-acceptance-20261212.tar`

- Archive size: 50,913,792 bytes
- Archive SHA-256: `A65515337A2CA115D934FFDD1A4CAB676CA519447963B8D306D9207150DBA5E9`
- Load command: `docker load -i securelearn-web-stage2-main-caf6dac-acceptance-20261212.tar`

**Registry status:** The image was not pushed to Docker Hub or another external registry. The archive is the local handoff deliverable; a separate Kubernetes host must receive the TAR, verify the SHA-256, and run `docker load` or `minikube image load` as appropriate.

## Acceptance decision

Stage 2 is accepted for the committed Docker configuration, exact PostgreSQL 17 runtime, application health, HTTP behaviour, database persistence, and local image archive handoff. The isolated test containers, network, and test volume are disposable and are not part of the delivered runtime. The image tag and TAR handoff artifact are retained locally.

This decision does **not** accept Stage 3 Kubernetes or Stage 4 Hybrid, and does not claim a registry publication.
