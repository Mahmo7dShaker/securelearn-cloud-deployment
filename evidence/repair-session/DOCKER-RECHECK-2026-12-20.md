# Docker Recheck — 2026-12-20

Executed on the Linux VM using an isolated Compose project and a newly generated temporary environment file with mode 600. Existing project `.env`, database and volumes were not used.

- Compose image build succeeded using the classic builder (Buildx plugin unavailable).
- PostgreSQL 17 container reached healthy state.
- Flask `/health`: HTTP 200, application and database connected.
- `/`: HTTP 200; `/login`: HTTP 200; `/quiz`: HTTP 302 to authentication as expected; `/health`: HTTP 200.
- First build + database startup + app readiness: 24.926 seconds. This is a cold build-inclusive value, not a warm application start time.
- `docker stats` snapshot: app 48.51 MiB; PostgreSQL 55 MiB.
- Separate controlled stop test: app endpoint returned no HTTP response while stopped (`000`); after `docker compose start app`, `/health` returned HTTP 200.
- Both temporary Compose projects, containers, networks, volumes and temporary environment files were removed. No existing user database was touched.

Stage 2 historical acceptance remains valid; this is an additional Linux VM recheck, not a replacement for the dated acceptance record.
