# Stage 2 — Docker Deployment

**Status:** In Progress — Docker Compose integration, health, restart/recreation persistence, and automated application validation have been exercised. Exact PostgreSQL 17 image runtime verification and receiver acceptance remain open.
**Latest Linux Compose evidence:** `evidence/stage-2-docker/30-linux-compose-acceptance.md`.
**Application/database validation:** `evidence/stage-1-vm/01-database-migrations-and-validation.md`.

## Objective and topology

Build a Docker image for the Flask application. Run Flask and PostgreSQL as two containers on the same Docker network. A volume must preserve database data across container restarts.

## Verified work

- Compose configuration and application image build were validated.
- Flask and PostgreSQL ran as separate containers on a shared network.
- Database health, application health, migrations, and Gunicorn startup were verified.
- HTTP health and homepage requests succeeded; guest learner routes redirected to login.
- Database marker persistence was verified after app container recreation and database container recreation with its named volume.
- 141 unit tests, Admin integration, LMS progress integration, content import/idempotency, and Python compile checks passed. Integration tests used disposable schemas.

The Compose acceptance run used a temporary PostgreSQL 16 override because the configured PostgreSQL 17 image pull stalled. Therefore PostgreSQL 17 exact-image runtime acceptance remains open.

## Remaining acceptance

- Verify the exact configured PostgreSQL 17 image can be pulled and run successfully in the target environment.
- Retain the exact final image tag/digest and full evidence for the PostgreSQL 17 run.
- Record receiver acceptance and handoff in `docs/handoff_log.md`.

## Acceptance gate

Stage 2 remains **In Progress** until the exact required image runtime is verified, evidence is retained, and the receiver accepts the image/runtime handoff.
