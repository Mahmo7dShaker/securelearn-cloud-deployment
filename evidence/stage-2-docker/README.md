# Stage 2 – Docker Evidence (SecureLearn)

Owner: Container Engineer (Yousif Alaa)
Branch: `stage2-docker`
Application source: `develop` @ `c18b978` (merged into this branch)

## 1. Result summary

| Requirement | Result |
|---|---|
| Docker Engine running | Done (`01-docker-version.txt`, `03-docker-info.txt`) |
| Flask image built from `deployment/docker/Dockerfile` | Done (`08-image.txt`) |
| `web` and `db` as separate services | Done (`05-compose-ps.txt`) |
| One shared Docker network | Done (`securelearn-net`, `10-networks.txt`) |
| Named volume for PostgreSQL | Done (`pgdata`, `09-volumes.txt`) |
| App connects to `db`, not `localhost` | Done (`07-compose-config-redacted.txt`, `06-health.txt`) |
| Restart of both services keeps data | Done (`13`, `14`, `15`) |
| Recreate `db` container without deleting volume keeps data | Done (`16`, `17`, `19`, `20`, `21`, `22`) |

## 2. Runtime contract (for the Kubernetes Engineer)

| Item | Value |
|---|---|
| Image tag | `securelearn-web:stage2` |
| Base image | `python:3.12-slim` |
| Container port | `5000` |
| Startup command | `gunicorn --bind 0.0.0.0:5000 "app:create_app()"` |
| Runs as | non-root user `appuser` (UID 10001) |
| Health endpoint | `GET /health` → 200 `{"application":"ok","database":"connected"}`; 503 when the database is unavailable |
| Image health check | Python `urllib` request to `/health` every 15 s |
| Required environment variables | `DATABASE_URL`, `SECRET_KEY`, `APP_ENV` |
| Database image | `postgres:16` |
| Database volume | `pgdata` mounted at `/var/lib/postgresql/data` |
| Database port | `5432`, internal to the Docker network only (not published) |

No credentials are baked into the image. Secrets are supplied at runtime through a local `.env` file that is **not committed** (listed in `.gitignore` and `.dockerignore`).

## 3. How to run

Create `.env` in the repository root (never commit it):

```
POSTGRES_PASSWORD=<letters-and-digits-only>
SECRET_KEY=<output of: python -c "import secrets; print(secrets.token_urlsafe(48))">
APP_ENV=production
```

Then:

```
docker compose config
docker compose up -d --build
docker compose ps
docker compose exec web python scripts/import_awareness_content.py
curl.exe -i http://localhost:5000/health
```

On the first start of an empty volume, PostgreSQL runs `database/schema.sql` and `database/seed.sql` automatically (mounted into `/docker-entrypoint-initdb.d`). The content importer is run manually afterwards.

Expected importer output: `Verified 15 modules, 32 active questions, 10 categories, 14 scenario questions.`

## 4. Persistence tests

A quiz attempt was submitted through the application (Attempt #1, saved at `2026-12-05 17:06:54.128779`).

**Test A – restart both services** (`docker compose restart`):
`/health` returned 200 with the database connected, and attempt `id = 1` was still present with the same timestamp.

**Test B – recreate the database container without removing the volume:**

1. `docker compose rm -sf db` removed the container; `docker volume ls` still listed the `pgdata` volume.
2. `docker compose up -d db` created a new container.
3. Container ID changed from `4991cbbe08ad…` (`16-db-container-id-before.txt`) to `b19144da33e6…` (`17-db-container-id-after.txt`).
4. Attempt `id = 1` was still present with the same timestamp (`21-result-after-recreate.txt`).

`-v` and `docker compose down -v` were deliberately not used, since they delete the volume.

## 5. Evidence index (`evidence/stage-2-docker/`)

| File | Content |
|---|---|
| `01-docker-version.txt` | Docker client and server versions |
| `02-compose-version.txt` | Docker Compose version |
| `03-docker-info.txt` | Docker Engine information |
| `05-compose-ps.txt` | Services status after first start |
| `06-health.txt` | `/health` response after first start |
| `07-compose-config-redacted.txt` | Resolved compose config, secrets hidden |
| `08-image.txt` | Built image listing |
| `09-volumes.txt` | Volume listing |
| `10-networks.txt` | Network listing |
| `12-result-before.txt` | Stored quiz result (see note 1) |
| `13`–`15` | After restart: services, health, stored result |
| `16`, `17` | Database container ID before and after recreation |
| `19`–`22` | After recreation: services, volumes, stored result, health |
| screenshots folder | Screenshots of the application and terminal (see note 2) |

## 6. Honest notes

1. `12-result-before.txt` was captured after the restart test, so its content matches `15`. The "before" state is shown by the quiz result screenshot and the first database query after submission.
2. Some screenshots were taken after the tests, not at the time. The text outputs above are the primary evidence.
3. The docker-compose file is at the repository root (`docker-compose.yml`), which is where it was tested. The Dockerfile is at `deployment/docker/Dockerfile`.
4. Secrets that appeared in terminal output during testing were local test values only. Use a freshly generated `SECRET_KEY` for any real deployment.

## 7. Portability notes from code review

- Configuration is read from environment variables (`DATABASE_URL`, `SECRET_KEY`, `APP_ENV`). Dependencies are pinned in `requirements.txt`.
- The default `DATABASE_URL` in code points to `127.0.0.1`. Inside a container this refers to the container itself, so `DATABASE_URL` must be set to the database service name (`db`).
- `app/__init__.py` creates the app at import time (`app = create_app()`). With `APP_ENV=production` and no `SECRET_KEY`, importing the module fails, so the app must not be imported during the image build.
- With `APP_ENV=development` and no `SECRET_KEY`, each Gunicorn worker generates its own random key, which can break sessions and CSRF across workers. Use `APP_ENV=production` with a fixed `SECRET_KEY`.
- The database is not initialised by the image. `schema.sql` and `seed.sql` run only on the first start of an empty volume, and the importer is run manually.
- The slim image has no `curl`, so the health check uses Python.
