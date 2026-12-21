# Stage 1 — Virtual Machine Deployment

**Status:** Implemented and runtime-tested — the existing Ubuntu Linux VM hosts PostgreSQL and the Nginx/Gunicorn application. The service restart and database-connected health check passed; remaining Stage 1 evidence is listed below.
**Latest environment evidence:** `evidence/stage-1-vm/00-vm-environment-inspection.md`.
**Latest database evidence:** `evidence/stage-1-vm/01-database-migrations-and-validation.md`.

## Objective and topology

Run the Flask service behind Nginx so it can be opened from the host browser. Run PostgreSQL on the same VM. The existing Linux VM is reused for the Stage 4 database component.

Target topology:

Host browser → Nginx (VM port 80) → Gunicorn/Flask (127.0.0.1:5000) → PostgreSQL (127.0.0.1:5432).

The selected implementation target keeps PostgreSQL on the same VM. Record actual VM IP and allocated resources rather than assuming values.

## Verified work

- An existing Ubuntu 26.04.1 LTS VMware guest is running at `<vm-host-address>`.
- PostgreSQL 18.6 is active and accepts local connections.
- Existing `securelearn_db` was backed up, upgraded through all 14 repository SQL migrations, and verified without loss of existing questions, lessons, quiz results, or answers.
- Application role permissions were checked and granted as required.
- 141 unit tests, Admin integration, LMS progress integration, content import/idempotency, and compile checks passed. Integration tests used disposable schemas and left none behind.

See the evidence files above for commands, scope, counts, and limitations.

## Remaining acceptance criteria

| ID | Acceptance criterion | Current state |
|---|---|---|
| VM-01 | Ubuntu Linux VM is provisioned and running | Existing Ubuntu VM is active and used for Stage 1 and the Stage 4 database. |
| VM-02 | VM reachable from host | **PASS** — Windows-host HTTP checks passed. |
| VM-03 | PostgreSQL runs on VM | **PASS** — PostgreSQL 18.6 active; local connection and database verified. |
| VM-04 | Flask runs on VM and connects to PostgreSQL | **PASS** — systemd/Gunicorn service active; health reports DB connected. |
| VM-05 | Nginx serves app to host browser | **PASS** — Nginx active; host-side routes previously returned HTTP 200. |
| VM-06 | Quiz workflow through Nginx | **OPEN**. |
| VM-07 | Result stored and retrievable through deployed app | Existing data preserved; deployed workflow not evidenced. |
| VM-08 | Setup is repeatable | Runbooks exist; clean-VM reproduction not demonstrated. |
| VM-09 | Restart/reboot behaviour verified | **PARTIALLY VERIFIED** — one controlled systemd Stop/Start-to-healthy check passed in 0.860 s; full VM reboot test remains open. |
| VM-10 | Environment/resources recorded | **PARTIAL** — OS, IP, memory, disk and PostgreSQL recorded; VM allocation/version evidence incomplete. |

## Remaining operational and acceptance work

- Capture a fresh browser-based quiz submission and result retrieval through the Stage 1 VM deployment if this evidence is required separately from the Stage 4 test.
- A full VM reboot test and clean-VM reproduction of the setup runbook have not yet been recorded. One systemd Stop/Start-to-healthy check passed in 0.860 s; see evidence/measurements/MEAS-2026-12-21-vm-controlled-follow-up.md.
- Rotate seeded administrator and student credentials before any public exposure.
- Never commit environment files, passwords, tokens, or database credentials.

## Acceptance gate

Stage 1 technical runtime is **Tested**. Final reviewer acceptance and the remaining reboot/reproducibility evidence are tracked separately in `docs/handoff_log.md`.


## Disk and application pre-deployment update (2026-12-12)

- The VMware virtual disk and Ubuntu root partition/filesystem have now been expanded to 30 GB. Current root usage is approximately 65%, with 9.9 GB available. See `evidence/stage-1-vm/02-disk-expansion-and-app-predeployment.md`.
- Production-mode Flask test-client checks pass: homepage HTTP 200 and `/health` HTTP 200 with PostgreSQL connected.
- The persistent Gunicorn/systemd and Nginx deployment script is available at `scripts/deploy_vm.sh` and passed shell syntax validation. It has not yet been run with root privileges.
- Stage 1 runtime is **Tested** after the systemd service correction and successful health/database check. A full VM reboot test, clean-VM runbook reproduction, and formal reviewer decision remain separate open items.


## Runtime re-verification addendum — 2026-12-20

The earlier statements above that Nginx was absent and the application service was not deployed are historical observations from 2026-12-12 and are superseded by this runtime check. On 2026-12-20, the Linux VM reported `securelearn`, `nginx` and `postgresql` active. From the Windows host, `/health`, `/`, `/login` and `/static/style.css` each returned HTTP 200. `/health` reported application `ok` and database `connected`. Database-backed Admin integration, LMS progress integration and content-import/idempotency checks passed against disposable schemas.

The service correction was subsequently executed with administrator authorization on 2026-12-20. The systemd unit now uses `/home/mahmoudshaker/SecureLearn/.venv/bin/gunicorn` and the correct repository working directory. The service, Nginx and PostgreSQL reported active; the application health response returned application `ok` and database `connected`. A full VM reboot test and clean-VM runbook reproduction remain unrecorded. A controlled systemd Stop/Start-to-healthy check subsequently passed in 0.860 s; the full procedure and limitations are in evidence/measurements/MEAS-2026-12-21-vm-controlled-follow-up.md. No additional VM is required for the current design.
