# Stage 1 VM — Disk Expansion and Application Pre-deployment Verification

**Date:** 2026-12-12 (Africa/Cairo)
**VM:** Ubuntu 26.04.1 LTS on VMware Workstation
**Repository revision before this evidence update:** `22a5153`

## Disk expansion

VMware virtual disk capacity was increased from 20 GB to 30 GB. The guest initially continued to show a 20 GB root partition and only 452 MB available because the partition and ext4 filesystem had not yet been expanded.

The guest partition was subsequently expanded. The final terminal screenshot and follow-up read-only verification show:

- Disk `/dev/sda`: 30 GB.
- Root partition `/dev/sda2`: 30 GB, ext4, mounted at `/`.
- Root filesystem: 30 GB total, approximately 19 GB used, 9.9 GB available, 65% utilization.

This resolves the earlier 98%-full root filesystem constraint. No database, table, or application data was intentionally deleted or recreated as part of the disk expansion.

## Application pre-deployment verification

Using the existing repository and existing environment file at `/home/mahmoudshaker/work/securelearn-pr2/.env` (secret values were not displayed or copied into Git):

- `APP_ENV=production` was used for a Flask test-client check.
- `GET /health`: HTTP 200, JSON indicated application OK and database connected.
- `GET /`: HTTP 200.
- Direct psycopg connection confirmed database `securelearn_db`, role `securelearn_app`, PostgreSQL 18.6.
- Existing Gunicorn 23.0.0 environment is available at `/home/mahmoudshaker/securelearn-cloud-deployment-stage2-check/.venv`.

These are pre-deployment application checks, not proof that a persistent systemd service or Nginx is running.

## Deployment preparation

A deployment script has been added at `scripts/deploy_vm.sh`. It is designed to:
- Reuse the existing database and application credentials; it does not create or replace a database.
- Install Nginx.
- Create a protected production environment file at `/etc/securelearn/securelearn.env` (root-owned, group-readable only by the application user).
- Create and enable the `securelearn.service` Gunicorn systemd unit.
- Configure Nginx as a reverse proxy to Gunicorn on loopback port 5000.
- Check Nginx configuration and verify the local HTTP health and homepage endpoints.

The script passed `bash -n` syntax validation. It has **not yet been run with root privileges**. Consequently Nginx/systemd deployment and Windows-host browser access remain pending.

## Remaining acceptance

- Run `sudo bash scripts/deploy_vm.sh` from the repository root in the Ubuntu terminal.
- Verify the service and Nginx status, then access `http://192.168.73.128/` from the Windows host.
- Exercise a real login and quiz submission, then verify result persistence.
- Verify restart and reboot behaviour.
- Obtain explicit course approval for VMware as an alternative to the VirtualBox platform specified in the stage proposal.
- Rotate seeded admin/student credentials before any non-lab/public exposure. TLS is not configured; this is an HTTP lab deployment only.
