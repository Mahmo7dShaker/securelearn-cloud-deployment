# Stage 2 – Docker Evidence (SecureLearn)

**Workstream owner:** Container Engineer (Yousif Alaa)
**Branch:** `stage2-docker`
**Application source:** `develop` at `c18b978` (merged into this branch)
**Evidence refresh:** 2026-12-06 (Africa/Cairo)

## 1. Acceptance summary

| Check | Observed result | Evidence |
|---|---|---|
| Docker Engine and Compose available | Verified | `01-docker-version.txt`, `02-compose-version.txt`, `03-docker-info.txt` |
| Flask image built | `securelearn-web:stage2` | `08-image.txt`, `26-image-runtime-contract.txt` |
| Separate Flask and PostgreSQL services | Both containers healthy at final check | `05-compose-ps.txt`, `23-final-compose-ps.txt` |
| Shared Docker network | Compose network configured for both services | `10-networks.txt`, `07-compose-config-redacted.txt` |
| Persistent PostgreSQL volume | Named volume `pgdata` | `09-volumes.txt`, `20-volume-after-recreate.txt` |
| Application-to-database connectivity | Health endpoint HTTP 200; database connected | `06-health.txt`, `24-final-health.txt`, `25-postgres-ready.txt` |
| Unit tests | 14 passed | `27-unit-tests.txt` |
| Smoke test | Passed | `28-smoke-test.txt` |
| Integration smoke test | Passed, including app routes, quiz submission, persistence and security validation | `29-integration-test.txt` |
| Restart persistence | Previously captured result remained available | `13-after-restart-ps.txt`, `14-after-restart-health.txt`, `15-after-restart-result.txt` |
| Database-container recreation persistence | Previously captured result remained available with named volume retained | `16-db-container-id-before.txt`, `17-db-container-id-after.txt`, `19-after-recreate-ps.txt`, `20-volume-after-recreate.txt`, `21-result-after-recreate.txt`, `22-health-after-recreate.txt` |

The selected unit tests were re-run on 2026-12-06 in the existing Linux `.venv` with Python 3.14.4 / pytest 9.2.0 and all 14 passed. The smoke test was re-run from the repository virtual environment and passed. The integration smoke test was re-run inside the running web container and passed. Live Compose configuration, service health, HTTP health and PostgreSQL readiness were also rechecked. Note: the production image does not contain the `tests/` directory or pytest; the smoke test therefore runs from the repository environment, while the integration script was already available in the container from the prior setup. The test command outputs currently recorded in files 27–29 are from the earlier 2026-12-06 run; this refresh confirms the same outcomes but does not overwrite those files with a new captured transcript.

## 2. Runtime contract

| Item | Value |
|---|---|
| Image tag | `securelearn-web:stage2` |
| Observed image ID | `sha256:b16e5da660c2d39f7930c742a561073dcd1de979cf7a7be54addfc6f03e48598` |
| Base image | `python:3.12-slim` |
| Container port | `5000/tcp` |
| Startup command | `gunicorn --bind 0.0.0.0:5000 "app:create_app()"` |
| Runtime user | `appuser`, UID 10001 |
| Health endpoint | `GET /health` |
| Connected health response | HTTP 200, `{"application":"ok","database":"connected"}` |
| Required app environment | `DATABASE_URL`, `SECRET_KEY`, `APP_ENV=production` |
| Database image | `postgres:16` |
| Compose database DNS | `db` |
| Database container port | `5432`, internal only |
| Named volume | `pgdata` at `/var/lib/postgresql/data` |

The image ID above is the ID reported by the Linux Docker Engine used for this run. It is not a Docker Hub digest and does not imply that the image was pushed to a registry.

## 3. Reproduction commands

Create a local `.env` in the repository root. Never commit it or reveal its values:

```bash
POSTGRES_PASSWORD="$(openssl rand -hex 24)"
SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
cat > .env <<EOF
POSTGRES_PASSWORD=$POSTGRES_PASSWORD
SECRET_KEY=$SECRET_KEY
APP_ENV=production
EOF
chmod 600 .env
```

Validate, build and run:

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl -i http://localhost:5000/health
docker compose exec db pg_isready -U securelearn_app -d securelearn_db
```

For the first start with an empty named volume, PostgreSQL applies `database/schema.sql` and `database/seed.sql`. The awareness content importer is a separate first-time setup step:

```bash
docker compose exec web python scripts/import_awareness_content.py
```

Do not re-run the importer routinely during a demonstration; content was already imported and verified in the tested environment.

## 4. Persistence evidence

**Restart check:** the earlier evidence set records the healthy services, successful health response and same quiz result after `docker compose restart`. See artifacts 13–15.

**Database container recreation check:** the earlier evidence set records the database container ID before and after recreation, the named volume still present, the same stored quiz result and successful health response. See artifacts 16–17 and 19–22. The volume was not removed. `docker compose down -v` was not used.

## 5. Evidence index

| File | Content |
|---|---|
| `01-docker-version.txt` | Docker client/server versions |
| `02-compose-version.txt` | Docker Compose version |
| `03-docker-info.txt` | Docker Engine information |
| `05-compose-ps.txt` | Initial service status |
| `06-health.txt` | Initial app/database health |
| `07-compose-config-redacted.txt` | Resolved Compose configuration with secrets redacted |
| `08-image.txt` | Built image listing |
| `09-volumes.txt` | Named volume listing |
| `10-networks.txt` | Network listing |
| `12-result-before.txt` | Stored quiz result; see note below |
| `13-after-restart-ps.txt` | Service status after restart |
| `14-after-restart-health.txt` | Health response after restart |
| `15-after-restart-result.txt` | Result retrieved after restart |
| `16-db-container-id-before.txt` | DB container ID before recreation |
| `17-db-container-id-after.txt` | DB container ID after recreation |
| `19-after-recreate-ps.txt` | Service status after DB recreation |
| `20-volume-after-recreate.txt` | Volume still present after DB recreation |
| `21-result-after-recreate.txt` | Result retrieved after DB recreation |
| `22-health-after-recreate.txt` | Health after DB recreation |
| `23-final-compose-ps.txt` | Fresh final Compose status, 2026-12-06 |
| `24-final-health.txt` | Fresh final HTTP health response, 2026-12-06 |
| `25-postgres-ready.txt` | Fresh PostgreSQL readiness response, 2026-12-06 |
| `26-image-runtime-contract.txt` | Fresh image ID, user, port and image healthcheck, 2026-12-06 |
| `27-unit-tests.txt` | Fresh pytest output: 14 passed, 2026-12-06 |
| `28-smoke-test.txt` | Fresh smoke-test output, 2026-12-06 |
| `29-integration-test.txt` | Fresh integration-test output, 2026-12-06 |
| `سكرينات/` | Previously captured application/terminal screenshots |
| `screenshots/` | Reserved for newly captured screenshots; currently no new screenshots were captured in the headless test session |

## 6. Evidence limitations and open items

1. `12-result-before.txt` was captured after the restart test, so its contents match `15-after-restart-result.txt`. The first quiz result is also visible in the previously retained application screenshot.
2. The screenshots under `سكرينات/` are existing screenshots from 2026-12-05, not screenshots taken during the 2026-12-06 test rerun. The 2026-12-06 refresh is represented by raw text outputs 23–29. No screenshot is misrepresented as newly captured. During this revalidation, no new screenshot utility or browser capture was available; the existing 2026-12-05 screenshots remain the only image evidence.
3. The test `tests/validate_seed.py` has not been verified against a separate disposable database and is not claimed as passed.
4. The image was validated locally. No Docker Hub or other registry push is claimed. The Minikube receiver must load or rebuild the image and record the digest on that host.
5. Receiver acceptance from the Kubernetes Engineer is pending and must be recorded in `docs/handoff_log.md` after the receiving deployment is verified.
6. `DATABASE_URL` must use `db` in Docker Compose. For Kubernetes it must use the actual PostgreSQL Service DNS name in the cluster.

## 7. Security and portability notes

- The image runs as non-root `appuser` (UID 10001).
- Secrets are supplied at runtime through `.env`; they are not baked into the image or committed.
- `SECRET_KEY` must be stable across Gunicorn workers and must be set when `APP_ENV=production`.
- The default application database host is not suitable for container-to-container communication; Compose overrides it with service DNS `db`.
- The slim image does not include curl; the image healthcheck uses Python urllib.
- PostgreSQL data is stored outside the writable container layer in the named volume.

## 8. Kubernetes handoff pointer

See `handoff/container-engineer/README.md` for the receiver-facing contract, image-loading command, environment-variable handling, health endpoint, probe guidance and acceptance checklist. Receiver acceptance remains pending.

## 9. Test-data note for the 2026-12-06 integration rerun

The integration smoke test deliberately submitted one anonymous demonstration attempt. The database query immediately afterwards returned the newest rows (descending by ID), including IDs 4 and 3 with the same 4-question test shape. These are generated test records, not production/student data. The 2026-12-06 persistence evidence still refers to the earlier recorded persistence run (attempt ID 1); do not confuse the new integration-test rows with that separate persistence demonstration.
