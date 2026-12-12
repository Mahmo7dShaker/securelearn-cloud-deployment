# Stage 1 — Virtual Machine Deployment

**Status:** In Progress; deployment acceptance not evidenced.
**Proposal source:** Updated SecureLearn proposal, Stage 1 description.

## Objective and topology

Create an Ubuntu Server VM using VirtualBox. Run the Flask service behind Nginx so it can be opened from the host browser. Run PostgreSQL on the VM. The selected implementation target is:

Host browser → Nginx (VM port 80) → Gunicorn/Flask (127.0.0.1:5000) → PostgreSQL (127.0.0.1:5432).

The proposal permits the data store on the same VM or on a second VM; this project plan selects the same VM. Record the actual VM IP and allocated resources rather than assuming values.

## Preconditions

- Application Developer has handed off a reproducible application revision, schema/seed/import steps, environment contract, health endpoint, and local test results.
- VM Engineer records VirtualBox version, Ubuntu release, CPU/RAM/disk allocation, network mode, VM IP, and package versions.
- Credentials are provisioned securely and are not committed.

## Acceptance criteria and evidence

| ID | Acceptance criterion | Verification | Required evidence |
|---|---|---|---|
| VM-01 | Ubuntu Server VM is created in VirtualBox and boots | Start/reboot VM and inspect console/login | evidence/stage-1-vm/VM-01-boot.png, VM settings screenshot |
| VM-02 | VM is reachable from host | Record guest IP; test host-to-VM reachability and HTTP port | VM-02-network.txt, host command output |
| VM-03 | PostgreSQL runs on the VM | Check service status and connect locally; record version | VM-03-postgresql.txt |
| VM-04 | Flask runs on the VM and connects to PostgreSQL | Check systemd service and /health; execute one DB-backed request | VM-04-app-health.txt, redacted logs |
| VM-05 | Nginx serves the app to the host browser | Run nginx -t; inspect listener; open http://<VM-IP>/ from host | VM-05-nginx.txt, host-browser screenshot |
| VM-06 | Quiz workflow works through Nginx | Submit a test quiz through host browser; inspect score and feedback | VM-06-quiz.png, redacted request/log output |
| VM-07 | Result is stored and retrievable | Confirm result appears in /history and query matching test record | VM-07-persistence.txt, screenshot |
| VM-08 | Setup is repeatable | Another contributor follows the runbook from a clean VM or documented reset | VM-08-reproduction.md, operator/revision |
| VM-09 | Restart behaviour is verified | Restart Flask/Nginx and reboot VM; repeat health and browser checks | VM-09-restart.txt, before/after logs |
| VM-10 | Environment and actual resource baseline is recorded | Capture CPU/RAM/disk allocation, OS and software versions | VM-10-environment.md |

## Runbook and evidence

Use deployment/vm/ubuntu-setup.md and deployment/vm/postgresql-setup.md. Store actual evidence under evidence/stage-1-vm/. Evidence must include date/operator, application revision, exact command/action, expected and actual result, pass/fail, and relevant redacted logs/screenshots.

## Acceptance gate

Stage 1 can be marked Accepted only when all mandatory criteria above pass, the VM runbook is reproducible, issues are recorded, and the receiver/reviewer decision is entered in docs/handoff_log.md.
