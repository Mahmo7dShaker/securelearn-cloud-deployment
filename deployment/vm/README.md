# Stage 1 – Virtual Machine Workstream

Owner: VM Engineer

Prepare Ubuntu Server in VirtualBox, configure reproducible networking, install PostgreSQL and Nginx, and document setup. This infrastructure preparation can begin before the application is ready.

Final application deployment waits for the Application Developer handoff: source commit, dependencies, schema/seed data, environment variables, port, start command and health endpoint.

Required evidence: VM IP/network mode, PostgreSQL status and connectivity, Nginx reverse proxy, host-browser access, stored/retrieved quiz attempt, repeatable setup steps.


## Current implementation status (2026-12-12)

- Existing Ubuntu guest root disk expanded to 30 GB; 9.9 GB free at last check.
- Existing PostgreSQL database and application role were retained. Application test-client health and homepage checks pass against PostgreSQL.
- Run `sudo bash scripts/deploy_vm.sh` from the repository root to install Nginx and configure the persistent Gunicorn/systemd service. The script reuses the existing environment file without printing secrets and does not create or replace the database.
- After deployment, verify `systemctl status securelearn nginx postgresql`, `curl http://127.0.0.1/health`, and Windows-host access to `http://<vm-host-address>/`.
- Do not claim Stage 1 acceptance until the real quiz workflow, result persistence, restart/reboot checks, and course approval of VMware are recorded.
