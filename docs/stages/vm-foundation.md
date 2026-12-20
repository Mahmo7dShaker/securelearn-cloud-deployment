# VM Database Foundation — Hybrid Prerequisite (Not Stage 1)

**Status:** Database foundation provisioned and locally verified. Hybrid network reachability and restricted remote access are not yet configured or accepted.
**Latest environment evidence:** `evidence/stage-1-vm/00-vm-environment-inspection.md`.
**Database migration evidence:** `evidence/stage-1-vm/01-database-migrations-and-validation.md`.

## Purpose

Stage 4 Hybrid requires PostgreSQL on an Ubuntu VM reachable from the Stage 3 Kubernetes-hosted application. This is a separate infrastructure prerequisite. It must not be labelled Stage 1 and is not included in the application-only Stage 1 branch.

## Verified foundation

- Ubuntu 26.04.1 LTS guest on VMware Workstation.
- Guest interface `ens33`, address `<vm-host-address>/24`.
- PostgreSQL 18.6 cluster `main`, port 5432, service active.
- Existing database `securelearn_db` retained and upgraded with all 14 repository SQL migrations.
- Application login role `securelearn_app` exists and has the required application-level table/sequence permissions.
- Database backup and post-migration data-preservation checks are documented.

## Remaining acceptance evidence

| ID | Requirement | Current state |
|---|---|---|
| VMF-01 | VM boots and resources recorded | **PARTIAL** — guest and OS observed; hypervisor allocation/settings evidence incomplete. |
| VMF-02 | VM reachable from intended Hybrid network | **OPEN** — no cluster-to-VM path demonstrated. |
| VMF-03 | PostgreSQL runs and accepts local connection | **PASS**. |
| VMF-04 | Database/user connection contract recorded | **PARTIAL** — database and role names recorded; secret-free endpoint contract still needs final review. |
| VMF-05 | Database access restricted to required source/network | **OPEN** — no Hybrid firewall/pg_hba allowlist configured. |
| VMF-06 | Hybrid network can connect to PostgreSQL | **OPEN**. |
| VMF-07 | Setup reproducible by another contributor | **OPEN**. |

## Safety constraints

- Do not create a second database for the Hybrid target unless an approved project change revises the proposal.
- Do not expose PostgreSQL broadly. Restrict access to the actual approved Kubernetes/VM network path.
- Keep credentials in a secure channel and Kubernetes Secrets, never in YAML literals or Git.
- The VM filesystem is critically constrained; resolve storage before installing or enabling additional services.

## Runbook

Use `deployment/vm/ubuntu-setup.md` and `deployment/vm/postgresql-setup.md`. Example service/config files are not proof of deployment.
