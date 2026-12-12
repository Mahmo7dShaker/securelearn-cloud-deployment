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
python -m compileall -q app scripts tests
python -m unittest discover -s tests -q
```

Database-backed integration tests must use a disposable database. Never point destructive test scripts at the primary project database.

## Repository and deployment status

The current project folder has a stale Git worktree pointer; Git history, branches, and remotes cannot currently be inspected from this copy. Do not assume branch integration or commit history is intact. Restore the original Git repository before merging branches or deleting branch references.

VM, Kubernetes, and hybrid deployment files are maintained as deployment assets. Verify each target environment before claiming it is deployed or accepted.
