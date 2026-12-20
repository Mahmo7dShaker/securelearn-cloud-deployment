# SecureLearn — Project Handoff

## Project

SecureLearn is a cybersecurity-awareness learning management system built with Flask and PostgreSQL. Students access courses, lessons and quizzes; administrators manage learning content, accounts and activity.

## Start here

1. Read [README](README.md).
2. Review [project scope](docs/project-scope.md) and [architecture](docs/architecture.md).
3. Follow the [Docker deployment guide](deployment/docker/README.md).
4. Review [testing](docs/testing.md) before running database-backed checks.
5. Consult [stage evidence](evidence/) and verify its date and scope.

## Docker quick start

Create a private `.env` from `.env.example`, set strong unique values for `POSTGRES_PASSWORD` and `SECRET_KEY`, then run from the repository root:

```bash
docker compose --env-file .env -f deployment/docker/compose.yaml config -q
docker compose --env-file .env -f deployment/docker/compose.yaml up -d --build
docker compose --env-file .env -f deployment/docker/compose.yaml ps
```

Open `http://127.0.0.1:5000` and check `/health`. PostgreSQL data is stored in the `securelearn_pgdata` named volume. Do not use `down -v` unless database deletion is intended.

## Tests

```bash
python -m pytest -q
python -m ruff check app scripts tests
python -m ruff format --check app scripts tests
python -m compileall -q app scripts tests
```

Database-backed integration tests must use a disposable database. Never point destructive test scripts at the primary project database.

## Repository synchronization

The canonical branch is `main`. The verified shared revision is `5e573b4484472b06a325ec63924d6c465ade4c30`. The Linux and Windows working copies were verified against `origin/main` at this revision with clean tracked and untracked Git status. Kubernetes manifests, including the PostgreSQL workload and threaded Gunicorn configuration, are included in this revision.

## Deployment position (2026-12-20)

- **Stage 1 — VM:** Not accepted. The VM deployment still requires a successful persistent application service behind Nginx, host-browser quiz workflow, result-persistence evidence, restart/reboot checks, and approval of the selected hypervisor against the course requirement.
- **Stage 2 — Docker:** Accepted historically for the exact source revision and isolated runtime documented in `evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md`.
- **Stage 3 — Kubernetes:** Runtime checks K8S-01 through K8S-08 and K8S-10 through K8S-12 passed. The manifests and K8S-09 repository criterion are now committed in the shared `main` revision. Final owner/integration-lead acceptance should be recorded separately; do not infer it from the push alone.
- **Stage 4 — Hybrid:** Not implemented or accepted. Do not describe it as deployed.

Never commit real environment files, passwords, API keys, tokens, private connection strings or machine-specific diagnostic data. Verify each target environment before claiming a deployment is operational or accepted.
