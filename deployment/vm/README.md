# Stage 1 – Virtual Machine Workstream

Owner: VM Engineer

Prepare the existing Ubuntu Server VM, configure reproducible networking, install PostgreSQL and Nginx, and document setup. The same VM hosts the Stage 1 application and the PostgreSQL component used by Stage 4.

Final application deployment waits for the Application Developer handoff: source commit, dependencies, schema/seed data, environment variables, port, start command and health endpoint.

Required evidence: VM IP/network mode, PostgreSQL status and connectivity, Nginx reverse proxy, host-browser access, stored/retrieved quiz attempt, repeatable setup steps.


## Current implementation status (2026-12-12)

- Existing Ubuntu guest root disk expanded to 30 GB; 9.9 GB free at last check.
- Existing PostgreSQL database and application role were retained. Application test-client health and homepage checks pass against PostgreSQL.
- Run `sudo bash scripts/deploy_vm.sh` from the repository root to install Nginx and configure the persistent Gunicorn/systemd service. The script reuses the existing environment file without printing secrets and does not create or replace the database.
- After deployment, verify `systemctl status securelearn nginx postgresql`, `curl http://127.0.0.1/health`, and Windows-host access to `http://<vm-host-address>/`.
- The VM service correction and application/database health check passed on 2026-12-20. A full VM reboot test and clean-VM runbook reproduction remain to be recorded; do not claim reviewer acceptance without the actual review decision.
