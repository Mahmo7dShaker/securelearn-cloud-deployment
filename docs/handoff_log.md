# Handoff Log

Record each formal transfer. Do not mark a handoff complete based only on a verbal notification.

## Entry template
- **Stage:**
- **Sender / role:**
- **Receiver / role:**
- **Deliverable and repository path:**
- **Commit / image tag:**
- **Configuration and commands supplied:**
- **Tests run and result:**
- **Evidence path:**
- **Open issues:**
- **Receiver decision:** Accepted / Rejected / Accepted with issues
- **Date:**
- **Next owner / action:**

## Application Developer → VM Engineer

- **Stage:** 1 — VM application integration.
- **Sender / role:** Application Developer.
- **Receiver / role:** VM Engineer.
- **Deliverable and repository path:** `app/`, `database/schema.sql`, `database/seed.sql`, `requirements.txt`, `.env.example`, `deployment/vm/`, `docs/application-handoff.md`.
- **Commit / image tag:** The PR head SHA for `feature/stage-1-app-handoff` is the exact handoff revision; see the linked PR.
- **Configuration and commands supplied:** `DATABASE_URL`, `SECRET_KEY`; Gunicorn `app:create_app()` bound to `127.0.0.1:5000`; Nginx listens on port 80 and proxies to loopback Flask; detailed instructions in `deployment/vm/`.
- **Tests run and result:** Local PostgreSQL connection, fresh-schema seed validation, health/home/quiz/history, quiz submission and stored result retrieval passed; 6/6 unit/security checks passed on developer workstation.
- **Evidence path:** `evidence/stage-1-vm/application-local-smoke-test.md`.
- **Open issues:** Ubuntu VM deployment, Nginx host-browser test, VM restart/reproducibility evidence and measurements remain with VM/integration workstreams.
- **Receiver decision:** Pending receiver review.
- **Date:** 2026-11-28.
- **Next owner / action:** VM Engineer deploys this branch/revision on Ubuntu and records Stage 1 evidence.
