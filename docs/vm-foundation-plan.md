# Hybrid VM Database Foundation ? Execution Plan

**Purpose:** Prepare the Ubuntu/PostgreSQL endpoint required by Stage 4 Hybrid.
**Boundary:** This is a separate infrastructure prerequisite. It is not Stage 1 and does not deploy the SecureLearn Flask application.

## Target

Prepare an Ubuntu Server VM in VirtualBox and run PostgreSQL on it. The Stage 3 Kubernetes-hosted Flask workload will later connect to this PostgreSQL service using the VM's reachable IP address. No Flask/Gunicorn or Nginx deployment is required for this database-foundation workstream.

## Preconditions

- The target VM owner and access method are confirmed.
- VirtualBox version, Ubuntu release, CPU/RAM/disk allocation and network mode are recorded.
- The required database name/user and approved credential delivery method are agreed.
- Network access is limited to the intended source path and PostgreSQL port.
- No database password, private key or secret is committed to Git.

## Work sequence

1. Create and boot Ubuntu Server VM; record its actual resource allocation and IP/network mode.
2. Install and update PostgreSQL on the VM.
3. Create the project database and least-privilege application role.
4. Configure PostgreSQL listener and access rules for the intended Hybrid network only.
5. Validate local database connection and record PostgreSQL version/database identity.
6. Validate remote connectivity from the intended Kubernetes/Hybrid network when available.
7. Record reproducible setup commands, actual results, and remaining limitations.

## Acceptance criteria

| ID | Criterion | Evidence | State |
|---|---|---|---|
| VMF-01 | Ubuntu VM boots and resources are recorded | `evidence/vm-foundation/VMF-01-boot.png` | Planned |
| VMF-02 | VM is reachable from intended Hybrid network | `evidence/vm-foundation/VMF-02-network.txt` | Planned |
| VMF-03 | PostgreSQL runs and accepts a local connection | `evidence/vm-foundation/VMF-03-postgresql.txt` | Planned |
| VMF-04 | Database/user connection contract is recorded securely | `evidence/vm-foundation/VMF-04-database-contract.md` | Planned |
| VMF-05 | Database access is restricted to required source/network | `evidence/vm-foundation/VMF-05-network-policy.txt` | Planned |
| VMF-06 | Intended Hybrid network can connect to PostgreSQL | `evidence/vm-foundation/VMF-06-connectivity.txt` | Planned |
| VMF-07 | Setup is reproducible by another contributor | `evidence/vm-foundation/VMF-07-reproduction.md` | Planned |

## Acceptance gate

The foundation is accepted only after PostgreSQL is verified locally, the intended remote network path is tested when available, access is appropriately restricted, actual environment details are recorded, and the Integration Lead records acceptance in `docs/handoff_log.md`. This acceptance is a prerequisite to Stage 4; it does not affect Stage 1 application status.
