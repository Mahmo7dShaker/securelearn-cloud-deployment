# Hybrid VM Database Foundation

**Workstream:** Separate infrastructure prerequisite for Stage 4 Hybrid. This is not Stage 1.

Prepare Ubuntu Server in VirtualBox and configure PostgreSQL as the Hybrid database endpoint. Record the actual VM address, network mode, resource allocation, PostgreSQL version, database identity, and restricted access policy.

This workstream does not include deploying the Flask application, Gunicorn, or Nginx on the VM. Stage 1 is application-only. Stage 4 runs the application on the Stage 3 Kubernetes cluster and connects it to this separate PostgreSQL endpoint.

The legacy `nginx.conf` file is a deprecated placeholder and must not be applied. See `docs/vm-foundation-plan.md` and `docs/stages/vm-foundation.md` for acceptance criteria. Store actual evidence under `evidence/vm-foundation/`. Never commit credentials.
