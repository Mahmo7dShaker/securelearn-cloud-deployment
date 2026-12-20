# Hybrid Readiness — 2026-12-20

## Current facts

- VM PostgreSQL 18.6 is online but listens only on `127.0.0.1:5432`.
- A Flask Pod connection attempt to `192.168.73.128:5432` returned connection refused.
- A temporary non-database listener on `192.168.73.128:55432` accepted a connection from the Minikube node source `192.168.49.2`.
- Current VM address `192.168.73.128` is DHCP-assigned and must be reconfirmed before deployment.
- Hybrid Kustomize overlay renders successfully and excludes the in-cluster PostgreSQL workload. It points Flask to `192.168.73.128` and removes the init container that waits for `postgres-service`.

## Prepared but not applied

- `deployment/hybrid/kustomization.yaml`
- `deployment/hybrid/namespace.yaml`
- `deployment/hybrid/configmap.yaml`
- `deployment/hybrid/deployment.yaml`
- `deployment/hybrid/service.yaml`
- `scripts/enable_hybrid_vm_postgres.sh`

The script validates the SCRAM role, takes configuration backups and a verified custom-format `pg_dump` backup, adds a narrow `pg_hba.conf` rule for `192.168.49.2/32`, and binds PostgreSQL to loopback plus the VM interface. It adds a UFW allow rule only if UFW is already active. It has not been executed.

## Blocker

Root authorization is required to modify PostgreSQL configuration and restart the service. The current session reports `sudo: a password is required`. Do not apply the Kubernetes overlay until the PostgreSQL network and authenticated SQL tests pass.
