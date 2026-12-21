# MEAS-2026-12-21-0828 — Read-only Runtime Snapshot
**Date/time:** 2026-12-21 08:28 EET
**Device:** Authoritative Ubuntu VM and its Minikube cluster
**Scope:** Read-only observation. No service, replica, database, file or configuration was changed.

## VM
- `securelearn`, `nginx`, `postgresql`: all `active`.
- systemd SecureLearn service cgroup `MemoryCurrent`: **18,382,848 bytes = 17.53 MiB**.
- Root filesystem: **31,524,319,232 bytes total; 24,041,811,968 bytes used; 5,962,747,904 bytes available; 81% used**.
- Repository working tree: **76,216,896 bytes = 72.68 MiB**.
- VM health request: **HTTP 200**, 0.071180 s total request time. This is request latency, not service startup.

## Kubernetes Stage 3
- Flask Deployment: **2/2 Ready**.
- PostgreSQL Deployment: **1/1 Ready**.
- Flask Pod cgroup memory:
  - 100,040,704 bytes = **95.41 MiB**.
  - 87,576,576 bytes = **83.47 MiB**.

## Hybrid Stage 4
- Flask Deployment: **2/2 Ready**.
- Flask Pod cgroup memory:
  - 88,203,264 bytes = **84.07 MiB**.
  - 87,113,728 bytes = **83.07 MiB**.
- Hybrid health request: **HTTP 200**, 0.052990 s total request time. This is request latency, not service startup.

## Method and limitations
- VM service memory was read from systemd `MemoryCurrent`.
- Pod memory was read from `/sys/fs/cgroup/memory.current` inside each running container because the Kubernetes Metrics API is unavailable.
- Memory values are point-in-time observations; no common idle stabilization interval or three-run repetition was applied.
- VM disk and repository measurements are different storage boundaries.
- This snapshot does not measure service startup, VM stop/recovery, or four-copy effort.
- No database query or application write was performed.
