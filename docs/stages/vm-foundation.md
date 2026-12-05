# VM Database Foundation - Hybrid Prerequisite (Not Stage 1)

**Status:** Planned prerequisite for Stage 4 Hybrid; not part of Stage 1 application delivery.

## Purpose
Stage 4 Hybrid requires PostgreSQL on an Ubuntu Server VM reachable from the Stage 3 Kubernetes-hosted application. This VM/database foundation is a separate infrastructure prerequisite. It must not be labelled Stage 1 and is not included in the application-only Stage 1 branch.

## Responsibility
The VM workstream prepares the Ubuntu VM, PostgreSQL service, protected database credentials, network route, and restricted database access. It records the actual VM address, network mode, resources and software versions. Credentials must be shared securely and never committed.

## Acceptance evidence
| ID | Requirement | Evidence |
|---|---|---|
| VMF-01 | Ubuntu VM boots and resources are recorded | `evidence/vm-foundation/VMF-01-boot.png` |
| VMF-02 | VM is reachable from the intended Hybrid network | `evidence/vm-foundation/VMF-02-network.txt` |
| VMF-03 | PostgreSQL runs and accepts a local connection | `evidence/vm-foundation/VMF-03-postgresql.txt` |
| VMF-04 | Database/user connection contract is recorded | `evidence/vm-foundation/VMF-04-database-contract.md` |
| VMF-05 | Database access is restricted to the required source/network | `evidence/vm-foundation/VMF-05-network-policy.txt` |
| VMF-06 | Hybrid network can connect to PostgreSQL | `evidence/vm-foundation/VMF-06-connectivity.txt` |
| VMF-07 | Setup is reproducible by another contributor | `evidence/vm-foundation/VMF-07-reproduction.md` |

The VM foundation is ready only when its database/network evidence is reviewed and accepted. It does not change Stage 1 scope.

## Runbook
Use `deployment/vm/ubuntu-setup.md` and `deployment/vm/postgresql-setup.md` for this separate workstream. Example service/config files are not proof of deployment.
