# Stage 1 — Virtual Machine Deployment

**Status:** In Progress — existing VMware Ubuntu guest and PostgreSQL database are confirmed; database migrations and automated application tests pass. Full VM application/Nginx/host-browser acceptance remains open.
**Latest environment evidence:** `evidence/stage-1-vm/00-vm-environment-inspection.md`.
**Latest database evidence:** `evidence/stage-1-vm/01-database-migrations-and-validation.md`.

## Objective and topology

The proposal specifies an Ubuntu Server VM using VirtualBox. Run the Flask service behind Nginx so it can be opened from the host browser. Run PostgreSQL on the VM.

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
| VM-01 | Ubuntu VM created in VirtualBox and boots | VMware guest exists; proposal requires VirtualBox. Equivalence approval is open. |
| VM-02 | VM reachable from host | Guest IP recorded; host reachability and port checks not yet evidenced. |
| VM-03 | PostgreSQL runs on VM | **PASS** — PostgreSQL 18.6 active; local connection and database verified. |
| VM-04 | Flask runs on VM and connects to PostgreSQL | DB integration tests pass; persistent VM service and /health are not deployed/evidenced. |
| VM-05 | Nginx serves app to host browser | **OPEN** — Nginx absent. |
| VM-06 | Quiz workflow through Nginx | **OPEN**. |
| VM-07 | Result stored and retrievable through deployed app | Existing data preserved; deployed workflow not evidenced. |
| VM-08 | Setup is repeatable | Runbooks exist; clean-VM reproduction not demonstrated. |
| VM-09 | Restart/reboot behaviour verified | **OPEN**. |
| VM-10 | Environment/resources recorded | **PARTIAL** — OS, IP, memory, disk and PostgreSQL recorded; VM allocation/version evidence incomplete. |

## Blocking constraints

- Root filesystem has approximately 469 MB free of 20 GB (98% used). Do not install Nginx/Gunicorn system-wide or start additional cluster workloads until storage is safely addressed.
- Nginx is not installed and the `securelearn` systemd unit is absent.
- The project proposal says VirtualBox; the observed guest is VMware. Obtain course approval before claiming VM-01.
- Rotate the seeded administrator and student credentials before exposing the application.
- Never commit environment files, passwords, tokens, or database credentials.

## Acceptance gate

Stage 1 remains **In Progress** until all mandatory criteria pass, the host-browser quiz and persistence workflow is evidenced, restart/reboot behaviour is verified, the runbook is reproducible, and the receiver/reviewer decision is recorded in `docs/handoff_log.md`.


## Disk and application pre-deployment update (2026-12-12)

- The VMware virtual disk and Ubuntu root partition/filesystem have now been expanded to 30 GB. Current root usage is approximately 65%, with 9.9 GB available. See `evidence/stage-1-vm/02-disk-expansion-and-app-predeployment.md`.
- Production-mode Flask test-client checks pass: homepage HTTP 200 and `/health` HTTP 200 with PostgreSQL connected.
- The persistent Gunicorn/systemd and Nginx deployment script is available at `scripts/deploy_vm.sh` and passed shell syntax validation. It has not yet been run with root privileges.
- Stage 1 remains **In Progress** until Nginx/systemd deployment, Windows-host browser workflow, quiz-result persistence, restart/reboot evidence, and VMware equivalence approval are complete.


## Runtime re-verification addendum — 2026-12-20

The earlier statements above that Nginx was absent and the application service was not deployed are historical observations from 2026-12-12 and are superseded by this runtime check. On 2026-12-20, the Linux VM reported `securelearn`, `nginx` and `postgresql` active. From the Windows host, `/health`, `/`, `/login` and `/static/style.css` each returned HTTP 200. `/health` reported application `ok` and database `connected`. Database-backed Admin integration, LMS progress integration and content-import/idempotency checks passed against disposable schemas.

The current service still uses Gunicorn from `/home/mahmoudshaker/securelearn-cloud-deployment-stage2-check/.venv` while its WorkingDirectory is `/home/mahmoudshaker/SecureLearn`. This environment mismatch is not accepted as final; `scripts/finalize_vm_service.sh` is prepared to align ExecStart with the current repository `.venv`. The script has not been run because this session has no sudo authorization.

The VM is a VMware guest, not VirtualBox. Technical reachability and app checks do not resolve the course's hypervisor requirement; written course/TA equivalence approval remains required. The live host-browser quiz submission/result retrieval, service restart/reboot test and formal receiver acceptance remain open. Stage 1 is therefore not marked Accepted.
