# VM Runtime Recheck — 2026-12-20

Environment: authoritative Linux Ubuntu VM; Windows used only as host-side test client.

## Observed results

- Linux services `securelearn`, `nginx`, `postgresql`: active.
- VM interface `ens33`: `192.168.73.128/24` (DHCP-assigned).
- Windows host requests to `http://192.168.73.128/health`, `/`, `/login`, `/static/style.css`: HTTP 200.
- `/health`: `{"application":"ok","database":"connected"}`.
- Database-backed Admin integration suite: passed against disposable schema.
- LMS progress integration suite: passed against disposable schema.
- Content import/idempotency integration suite: passed against disposable schema.
- Live DB inventory: users=2, categories=19, quizzes=10, questions=44, quiz_results=2, schema_migrations=14.
- `~/.local/pg-password` mode corrected from 664 to 600. No password value was read or logged.

## Open conditions

- systemd `ExecStart` still points at the older `securelearn-cloud-deployment-stage2-check/.venv`; current repo `.venv` is not yet the service environment.
- `scripts/finalize_vm_service.sh` is prepared and syntax-checked but not executed because sudo authorization is unavailable.
- Service restart/reboot behaviour and live browser quiz/result workflow remain to be captured.
- VMware is used; course approval for equivalence to the VirtualBox wording remains outstanding.
- Stage 1 is not marked Accepted.
