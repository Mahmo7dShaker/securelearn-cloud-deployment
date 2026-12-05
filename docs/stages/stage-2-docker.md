# Stage 2 — Docker Deployment

**Status:** Planned; no Docker build/runtime acceptance is recorded.
**Proposal source:** Updated SecureLearn proposal, Stage 2 description.

## Objective and topology

Build a Docker image for the Flask application. Run Flask and PostgreSQL as two containers on the same Docker network. A volume must preserve database data across container restarts.

## Preconditions

- Application handoff is accepted.
- Container Engineer has the Dockerfile and Compose configuration reviewed.
- Application port, startup command, health endpoint, SECRET_KEY, and DATABASE_URL contract are documented.
- Base image and Python dependencies are pinned to reproducible versions where possible.
- No secret is baked into an image or committed to the repository.

## Acceptance criteria and evidence

| ID | Acceptance criterion | Verification | Required evidence |
|---|---|---|---|
| DOCKER-01 | Flask application image builds | Run docker build with recorded revision/tag; inspect build exit code | evidence/stage-2-docker/DOCKER-01-build.txt, image tag/digest |
| DOCKER-02 | Flask and PostgreSQL run as two separate containers | Run docker compose up -d; inspect docker compose ps | DOCKER-02-containers.txt |
| DOCKER-03 | Both containers share the same Docker network | Inspect Compose network and container network attachments | DOCKER-03-network.txt |
| DOCKER-04 | Flask can connect to PostgreSQL using service DNS | Check app health and execute DB-backed route from app container | DOCKER-04-connectivity.txt |
| DOCKER-05 | Database volume is attached and persistent | Inspect volume mount and write a uniquely identified test quiz result | DOCKER-05-volume.txt, DB query output |
| DOCKER-06 | Data survives container restart | Restart both services; retrieve the same test result | DOCKER-06-restart-persistence.txt |
| DOCKER-07 | Data survives database container recreation | Recreate the DB container without deleting the named volume; verify same result | DOCKER-07-recreation-persistence.txt |
| DOCKER-08 | Application is reachable and quiz workflow works | Open published app endpoint; submit quiz; inspect result/history | DOCKER-08-workflow.png, request/log output |
| DOCKER-09 | Rebuild and startup are repeatable | Rebuild from documented command and recorded source revision | DOCKER-09-reproduction.md |
| DOCKER-10 | Resource/environment baseline is recorded | Record Docker Engine, image, container limits, disk and idle memory | DOCKER-10-environment.md |

## Commands and evidence

Capture exact commands/output for build, startup, status, logs, network inspection, volume inspection, restart, recreation, and cleanup. Use docker compose down without -v when testing persistence; deleting the volume destroys the evidence data.

## Handoff to Kubernetes

Container Engineer hands Amr the exact image tag/digest, build revision, image-loading instructions for Minikube, container port, startup command, environment contract, health endpoint, test output, and known issues. Amr records receipt and acceptance in docs/handoff_log.md.

## Acceptance gate

Stage 2 can be marked Accepted only when all mandatory criteria pass, evidence is retained, and the receiver accepts the image/runtime handoff.
