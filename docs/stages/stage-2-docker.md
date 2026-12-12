# Stage 2 — Docker Deployment

**Status:** **Accepted — final Docker runtime verification completed on 2026-12-12.** The exact configured PostgreSQL 17 image, application health, HTTP behaviour, database persistence, and local image archive handoff passed.
**Final acceptance evidence:** `evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md`.
**Source revision:** `main` at `caf6dac7e7157a2f203866efe3ca1437b1ac2a6c`.
**Receiver-side Stage 3 acceptance:** Pending. The image archive is locally available; the Kubernetes Engineer must receive it, verify its SHA-256, load it on the target host, and validate the Kubernetes runtime contract.

## Objective and topology

Build a Docker image for the Flask application. Run Flask and PostgreSQL as two containers on the same Docker network. A named volume preserves database data across container recreation.

## Final verification results

- Clean source snapshot created from `main`; the built migration runner blob matched the committed source.
- `docker compose config -q` passed with temporary, disposable environment values. No real `.env` or secret values were committed or recorded.
- Application image built successfully from the committed Dockerfile.
- Exact Compose database image `postgres:17-alpine` ran successfully; server reported PostgreSQL 17.12.
- PostgreSQL and application containers both reached `healthy`.
- `GET /health` returned HTTP 200 with application OK and database connected.
- Homepage returned HTTP 200; guest learner route returned HTTP 302 as expected.
- Migration ledger contained 14 applied migrations.
- Application ran as non-root `appuser`.
- A disposable database marker survived PostgreSQL container recreation and application container recreation using the named volume.
- Application health and homepage remained successful after both recreation operations.

## Image and local handoff

- Tag: `securelearn-web:stage2-main-caf6dac-acceptance-20261212`.
- Image ID / local digest: `sha256:a24d8ea6279917f172535afffdf746e90f71f2df77027da9e9ed01bd283c5055`.
- Platform: `linux/amd64`; runtime user: `appuser`.
- TAR archive: `Downloads/SecureLearn-Stage2-Handoff-20261212/securelearn-web-stage2-main-caf6dac-acceptance-20261212.tar`.
- Archive SHA-256: `A65515337A2CA115D934FFDD1A4CAB676CA519447963B8D306D9207150DBA5E9`.
- Load command: `docker load -i securelearn-web-stage2-main-caf6dac-acceptance-20261212.tar`.

The archive is a local handoff artifact. It has not been pushed to Docker Hub or another registry. Receiver-side Kubernetes loading and acceptance remain pending and are tracked separately from Stage 2's completed Docker acceptance.

## Scope and operational notes

- The Windows working checkout had unrelated local modifications and an untracked fixture folder. Those were excluded from the clean source archive and left untouched.
- Tests ran under a dedicated Compose project, dedicated network, named volume, host port 5517, and newly generated disposable credentials. Existing containers and volumes were not reused.
- The disposable acceptance stack and temporary credential files are test-only; do not use them as the persistent project deployment.
- `SESSION_COOKIE_SECURE=0` in Compose is for local HTTP testing only. Public deployment requires HTTPS and secure cookies, plus rotated demo credentials.
- Stage 2 acceptance does not imply Stage 3 Kubernetes or Stage 4 Hybrid acceptance.
