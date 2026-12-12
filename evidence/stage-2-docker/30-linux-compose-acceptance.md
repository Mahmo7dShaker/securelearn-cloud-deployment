# Linux Docker Compose Acceptance Run

**Date:** 2026-12-12  
**Host:** Ubuntu 26.04.1 LTS, x86_64  
**Repository revision:** `b12d01f2fc7eb099a6151afa247afdd17905d750` (main)  
**Test project:** `securelearn-compose-acceptance`  
**Host port:** `127.0.0.1:5517`  
**Database:** Disposable PostgreSQL 16 container and a newly created project-specific named volume.

## Results

| Check | Result |
|---|---|
| Original Compose configuration interpolation/validation | PASS (`docker compose config -q`) |
| Application image build from the repository Dockerfile | PASS |
| PostgreSQL service startup and health check | PASS |
| Application waits for healthy database | PASS |
| Ordered SQL migrations applied on application startup | PASS |
| Gunicorn application startup | PASS |
| `GET /health` | PASS — application OK, database connected |
| Homepage | PASS — HTTP 200 |
| Guest access to `/my-learning` | PASS — HTTP 302 to login |
| Guest access to `/courses/1` | PASS — HTTP 302 to login |
| Application container recreation | PASS |
| Database marker retained after app recreation | PASS |

## PostgreSQL image deviation

The repository Compose file specifies `postgres:17-alpine`. The Linux host could not complete the pull of that image during this run; the registry pull remained stalled. To complete the application/Compose integration test without changing the tracked Compose file, a temporary external Compose override selected the locally available `postgres:16` image.

Therefore, the Compose application/database lifecycle was exercised end-to-end, but the exact declared PostgreSQL 17 image has **not** been runtime-validated on this host. Re-run the same acceptance procedure with the unmodified Compose file once `postgres:17-alpine` can be pulled.

## Isolation and cleanup

- Used a new project name, generated temporary credentials, a new database, and a new named volume.
- Did not reuse or alter the existing `securelearn-cloud-deployment-stage2-check_pgdata` or `minikube` volumes.
- Removed only the disposable Compose containers, network, volume, and test images after verification.
- Removed the temporary environment file and Compose override. No test credentials were committed.

## Stage 3 / Stage 1 environment blockers observed

- The existing Minikube profile is present but stopped. A separate acceptance profile could not be started safely: the Linux root filesystem had only about 330 MB free and the host had about 4.1 GiB RAM. The attempted incomplete profile was removed; the pre-existing `minikube` profile and its volume were left untouched.
- No `/dev/kvm`, VirtualBox, QEMU, or `virt-install` executable was available on this host. The host therefore cannot currently provide the required VirtualBox Ubuntu Server VM.
- Stage 3 manifests in the repository remain placeholders, not deployable Kubernetes resources.
- Stage 4 Hybrid depends on an accepted Stage 1 VM database and an accepted Stage 3 cluster, so it cannot be truthfully tested or accepted yet.

## Acceptance decision

**Stage 2 Compose:** Application/DB integration checks passed using the temporary PostgreSQL 16 override; exact PostgreSQL 17 image verification remains open.  
**Stage 1 VM:** Not accepted.  
**Stage 3 Kubernetes:** Not accepted.  
**Stage 4 Hybrid:** Not accepted.

Do not mark the full project deployment complete until the VM, Kubernetes, and Hybrid acceptance criteria in the stage plans have been demonstrated with retained evidence.
