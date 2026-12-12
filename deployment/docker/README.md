# SecureLearn Docker deployment

Run the Flask application and PostgreSQL as separate containers. PostgreSQL data is stored in the named `securelearn_pgdata` volume. The database schema and seed accounts are initialized only when that volume is first created; the app container then applies the ordered SQL migrations before Gunicorn starts.

## One-time configuration

1. Copy the repository `.env.example` to `.env` if you do not already have a local `.env`.
2. Set `POSTGRES_PASSWORD` to a long random hexadecimal value (for example, generate one with Python `secrets.token_hex(32)`). This value is interpolated into the container connection URL, so keep it URL-safe.
3. Set `SECRET_KEY` to a separate strong random secret. Do not reuse a database password.
4. Change the seeded `admin` and `student` demo passwords before exposing the application to anyone else. The seed credentials are documented in `.env.example`.
5. Never commit `.env` or share it with the image.

The Compose file reads `.env` from the repository root. It does not reuse the local host `DATABASE_URL`; it constructs a private service-to-service URL for the `db` container.

## Validate and start

From the repository root:

```powershell
docker compose -f deployment/docker/compose.yaml config -q
docker compose -f deployment/docker/compose.yaml build
docker compose -f deployment/docker/compose.yaml up -d
docker compose -f deployment/docker/compose.yaml ps
```

Open `http://127.0.0.1:5000`. The app health endpoint is `http://127.0.0.1:5000/health`.

## Persistence and shutdown

```powershell
docker compose -f deployment/docker/compose.yaml down
docker compose -f deployment/docker/compose.yaml up -d
```

The named volume is retained by `down`. **Do not run `down -v`** unless you intentionally want to delete the container database.

## Backup

Use PostgreSQL backup tooling against the `db` service before upgrades or destructive maintenance. Keep database dumps and `.env` outside source control and restrict access to them.

## Notes

- The application is bound to `127.0.0.1:5000` on the host by default; place a properly configured TLS reverse proxy in front before public exposure.
- `SESSION_COOKIE_SECURE` is `0` for this local HTTP Compose profile. Set it to `1` behind HTTPS.
- The Postgres init scripts run only for an empty data volume. Existing volumes are not reseeded.
- The application container uses a non-root user and its health check uses `/health`.