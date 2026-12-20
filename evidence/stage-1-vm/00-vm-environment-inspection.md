# Stage 1 VM Environment — Read-only Inspection

**Inspection date:** 2026-12-12 (Africa/Cairo)
**Repository revision at inspection:** `ea92145` (main)
**Operator:** project verification session
**Scope:** Read-only inspection of the connected Linux VM. No packages, services, database settings, credentials, or data were changed.

## Confirmed environment

| Item | Observed value | Result |
|---|---|---|
| Virtualization platform | `systemd-detect-virt`: `vmware` | PASS — this Linux system is already a VM |
| Guest identity | `VMware, Inc.` / `VMware Virtual Platform` (previous system inspection) | PASS |
| Operating system | Ubuntu 26.04.1 LTS, x86_64 | Recorded |
| Guest interface | `ens33`, `<vm-host-address>/24` | Recorded |
| Root filesystem | 20 GB total, approximately 473 MB free (98% used) | Capacity risk |
| Memory | Approximately 4.1 GiB total | Recorded |
| PostgreSQL cluster | PostgreSQL 18, cluster `main`, port 5432, status `online` (`pg_lsclusters`) | PASS |
| PostgreSQL readiness | `pg_isready -h 127.0.0.1 -p 5432`: accepting connections | PASS |
| PostgreSQL systemd meta-service | `active` | PASS |
| Nginx executable | Not found in PATH | NOT PRESENT in this inspection |
| Gunicorn executable | Not found in PATH | NOT PRESENT in system PATH; a project virtualenv was not exhaustively searched |
| `securelearn.service` | systemd reports unit not found | NOT PRESENT under this unit name |
| Nginx service | `inactive`; executable not found | NOT RUNNING / NOT INSTALLED in this inspection |

## Access limitations and unverified items

- Non-interactive `sudo -n -u postgres psql` was denied because this session does not have passwordless sudo. Database names, roles, schema, and the SecureLearn database identity were therefore **not inspected**. No attempt was made to bypass authentication or alter PostgreSQL.
- This inspection did not establish whether a differently named application service, an alternate reverse proxy, or an app process outside the current user's process visibility exists.
- Host-to-guest reachability from the Windows host, browser access through port 80, quiz submission through the VM endpoint, and result persistence on this VM were not exercised in this read-only session. Existing historical/local application smoke tests are not substitutes for those VM checks.
- The repository Stage 1 plan explicitly says VirtualBox. The current guest is VMware. The VM exists and is running, but course acceptance of VMware instead of VirtualBox must be confirmed; do not represent this as VirtualBox evidence.
- The filesystem is critically constrained (98% used). Do not install Nginx, create another VM, pull images, or start Kubernetes until storage is reviewed and safely increased/cleaned.

## Acceptance assessment

This inspection corrects the earlier inaccurate claim that no VM existed. It confirms a running VMware Ubuntu guest and an online, locally accepting PostgreSQL 18 cluster. It does **not** establish full Stage 1 acceptance: Nginx and the named SecureLearn systemd service were not found, and the host-browser quiz/persistence/reboot criteria remain unverified in this session. No acceptance status has been changed.

## Commands used

```bash
systemd-detect-virt
uname -a
cat /etc/os-release
ip -brief address show ens33
df -h /
free -h
pg_lsclusters
pg_isready -h 127.0.0.1 -p 5432
systemctl is-active postgresql nginx securelearn
command -v nginx
command -v gunicorn
sudo -n -u postgres psql -Atqc "SELECT datname FROM pg_database WHERE datistemplate = false ORDER BY datname;"
```

The final command was denied by sudo policy and is recorded as unverified, not passed.

## Follow-up addendum — database identity and migration verification (2026-12-12)

The initial read-only inspection above correctly records that its non-interactive sudo query was denied at that time. This was later resolved by running the privileged commands interactively in the VM terminal and by using the existing application database connection for read-only inspection. The earlier limitation is historical, not the final database status.

Confirmed after follow-up:
- Database: `securelearn_db`.
- Login role: `securelearn_app`.
- Server: PostgreSQL 18.6 on x86_64 Ubuntu.
- Existing database backup was created and archive-validated.
- All 14 repository SQL migrations were applied; see `01-database-migrations-and-validation.md`.
- Existing question, lesson, quiz-result and answer records were preserved.
- Nginx remains absent; the persistent `securelearn` service remains absent.
- The 98% root filesystem usage remains a deployment blocker.

The initial inspection was read-only; the later migration run was a separate, explicitly approved database change and is documented in the follow-up evidence file.
