# SecureLearn — Project Handoff

## What the project is

SecureLearn is a cybersecurity-awareness learning management system built with Flask, PostgreSQL, Jinja templates, CSS, and vanilla JavaScript. Students work through courses, lessons, and quizzes. Administrators manage learning content, question banks, accounts, and activity.

## Start here

1. Read the root [README](README.md).
2. Review [project scope](docs/project-scope.md) and [architecture](docs/architecture.md).
3. Follow the [Docker deployment guide](deployment/docker/README.md) for the supported local Compose setup.
4. Review [testing](docs/testing.md) before running database-backed checks.
5. Use [evidence](evidence/) for recorded verification; check timestamps and environment before relying on historical results.

## Docker quick start

Create a private `.env` from `.env.example`, then set strong, unique values for `POSTGRES_PASSWORD` and `SECRET_KEY`. Do not share or commit the file.

From the repository root:

```powershell
docker compose --env-file .env -f deployment/docker/compose.yaml config -q
docker compose --env-file .env -f deployment/docker/compose.yaml up -d --build
docker compose --env-file .env -f deployment/docker/compose.yaml ps
```

Open `http://127.0.0.1:5000` and check `http://127.0.0.1:5000/health`.

The PostgreSQL data directory is stored in the `securelearn_pgdata` named volume. Do not use `down -v` unless you intend to delete the database volume.

## Tests

```powershell
python -m pytest -q
python -m ruff check app scripts tests
python -m ruff format --check app scripts tests
python -m compileall -q app scripts tests
```

Database-backed integration tests must use a disposable database. Never point destructive test scripts at the primary project database.

## Repository and deployment status

The current Windows project folder and the Linux VM project copy both expose a working Git repository: `git status`, `git log`, and remote inspection work. The audited local `main` HEAD was `bf134d9` and matched `origin/main` at the time of review. Both working trees contain local modifications/untracked files; those changes are not committed or pushed. Review `git status` and inspect diffs before any commit, branch merge, cleanup, or deployment. Do not infer that local changes are part of the remote branch.

## Current deployment position (2026-12-20)

- **Stage 1 VM:** Not accepted. Ubuntu VM, PostgreSQL, and Nginx are present; the current `securelearn.service` unit still has a stale `WorkingDirectory` pointing to a missing path. The app endpoint currently returns HTTP 502 because Gunicorn cannot start. The intended project directory is `/home/mahmoudshaker/SecureLearn`; the Linux `scripts/deploy_vm.sh` already uses this path. Updating the systemd unit and restarting it requires administrator privileges on the VM.
- **Stage 2 Docker:** Accepted historically for the exact source revision and isolated runtime recorded in `evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md`. The test containers/volume were disposable and are not the currently running VM service.
- **Stage 3 Kubernetes:** Runtime deployment verified on the Linux VM's Minikube cluster on 2026-12-20. K8S-01 through K8S-08, K8S-10 persistence, K8S-11 PostgreSQL version alignment, and K8S-12 authenticated application integration checks passed. PostgreSQL 17.12 now matches Docker Compose. K8S-09 remains pending shared-repository review/commit.
- **Stage 4 Hybrid:** Not implemented or accepted. Do not describe it as deployed.

The Windows copy of `scripts/deploy_vm.sh` has been corrected to use the same `/home/mahmoudshaker/SecureLearn` `APP_DIR` as the Linux copy. The script syntax was checked on the Linux copy; the Windows and Linux copies now declare the same application directory. Verify each target environment before claiming a deployment is operational or accepted.
