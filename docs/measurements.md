# Measurements and Comparison

The Integration & Measurement Lead records measurements under controlled and documented conditions.

For every observation, record deployment model, date/time, machine resources, request/test scenario, number of repetitions, measured value, units and relevant notes. Compare only equivalent application operations and test conditions across VM, Containers, Kubernetes and Hybrid. Preserve raw observations and explain limitations; do not fabricate or infer measurements.

## Current observations — 2026-12-20

Environment: Stage 1 Linux VM, Ubuntu 26.04.1 LTS, kernel 7.0.0-38-generic, 4.1 GiB RAM, 2.0 GiB swap, 30 GiB root filesystem. PostgreSQL 18.6 and Nginx 1.28.3 are installed. Observations below describe the current VM only; they are not a cross-platform benchmark.

| ID | Dimension | Observation | Status / limitation |
|---|---|---|---|
| MEAS-01 | Service start-up time | Not measured. The systemd unit fails before Gunicorn starts because its WorkingDirectory points to a missing directory. No successful readiness timestamp exists. | Blocked pending systemd path correction and privileged restart. |
| MEAS-02 | Disk space used | SecureLearn project directory: 81 MiB. VM root filesystem: 30 GiB total, 20 GiB used, 8.9 GiB available (69% used). | Measured once on the VM; `du -sh` project directory and `df -h /`; not a Docker/Kubernetes comparison. |
| MEAS-03 | Idle memory consumption | Whole-VM snapshot: 4.1 GiB total, 1.5 GiB used, 167 MiB free, 2.6 GiB buff/cache, 2.5 GiB available; swap 116 KiB used of 2.0 GiB. | Measured once using `free -h`; not an app-only RSS measurement and the service was not healthy/idle. |
| MEAS-04 | Behaviour when application is stopped | No controlled stop test was run. At inspection time Gunicorn was not listening on 127.0.0.1:5000 and Nginx returned HTTP 502 for `/health`. | Observed failure state, not a stop/recovery experiment. Do not treat this as a measured stop-behaviour result. |
| MEAS-05 | Effort required to run four copies of application | Not measurable in the current delivered state. Stage 3 Kubernetes and Stage 4 Hybrid are not implemented; no four-copy deployment procedure exists to time. | Deferred until all four deployment models are available. |

## Measurement controls and follow-up

- MEAS-01 requires a successful systemd restart and repeated timing from restart command to HTTP 200 readiness. Record each run separately.
- MEAS-02 should be repeated with clearly defined boundaries for VM, Docker image/containers/volumes, and Kubernetes resources.
- MEAS-03 must distinguish whole-host/guest memory from application/container/Pod memory and use the same idle stabilisation period.
- MEAS-04 must be a controlled stop/start test with endpoint status, process state, data persistence, and recovery recorded. The current 502 is only a baseline failure observation.
- MEAS-05 must state what counts as one copy, the exact command sequence, operator actions, elapsed time, and any resource constraints. Do not estimate it before the four-copy deployment exists.

## Repair-session measurements — 2026-12-20 (Linux VM)

These are observed snapshots, not a fully controlled four-model benchmark. Record the boundary and caveat with every value.

| Deployment / dimension | Observed value | Method and limitation |
|---|---:|---|
| VM disk | 30 GiB total, 23 GiB used, 5.8 GiB available, 80% used | `df -h /`; current Linux VM snapshot. Repository working tree `du -sh`: 82 MiB. |
| Docker startup | 24.926 s | Isolated Compose project, first build + DB startup + app readiness; not a warm start-only measurement. Temporary DB volume and containers were removed afterward. |
| Docker app memory | 48.51 MiB | `docker stats --no-stream` on the isolated app container shortly after readiness. |
| Docker PostgreSQL memory | 55 MiB | `docker stats --no-stream` on the isolated PostgreSQL 17 container shortly after readiness. |
| Kubernetes Flask Pod memory | 83.8 MiB and 92.9 MiB | `memory.current` from each of the two live Pods; metrics-server API unavailable. |
| Kubernetes scale 2 → 4 | 7.988 s | `kubectl scale deployment/flask-app --replicas=4` to 4 Ready replicas; endpoint remained HTTP 200; restored to 2 Ready replicas afterward. |
| VM app start-up | Not measured | Requires administrator-authorized systemd service update/restart. |
| Hybrid | Not measured | PostgreSQL is not yet reachable from the Minikube node. |
| Controlled stop/recovery | Not measured | Still to be captured for VM, Docker and Kubernetes under comparable conditions. |

Do not compare the 24.926-second Docker first-build value directly with a Kubernetes scale time; they measure different operations. Repeat all measurements after Hybrid is operational, using a consistent warm/cold definition, idle stabilisation period and resource boundary.


## Controlled stop/recovery refresh — 2026-12-20

- **Docker:** In an isolated Compose project, stopping only the Flask container made the endpoint unavailable (`000`); starting the app container restored `/health` to HTTP 200. The temporary stack and volume were removed afterward.
- **Kubernetes:** Scaling the Flask Deployment to zero made the NodePort endpoint unavailable (`000`); scaling back to two restored 2/2 Ready Pods and `/health` HTTP 200.
- **VM:** Not tested because service restart requires sudo authorization and the current systemd unit still points to the older virtualenv.
- **Hybrid:** Not testable until PostgreSQL accepts the restricted Minikube source and the overlay is deployed.

The Docker and Kubernetes tests are controlled stop/recovery checks, not host/VM power-loss tests. No VM reboot test is claimed.


## Stage 4 Hybrid current Linux measurements — 2026-12-20

These values are from the current Linux VM and current Minikube cluster. The earlier HYB-05 source evidence dated 2026-12-18 remains unchanged and is historical.

| Dimension | Current observation | Method / limitation |
|---|---:|---|
| Stage 2 image content size in Minikube containerd | 51.2 MB | `minikube ssh -- sudo crictl images`; current `securelearn-web:stage2` listing. |
| VM PostgreSQL database size | 10 MB | `pg_database_size(current_database())` queried from a Stage 4 Pod. |
| Stage 4 idle Pod memory | 83.0 MiB and 83.5 MiB | cgroup `memory.current` after returning to two Ready replicas. |
| Whole VM memory snapshot | 4.1 GiB total, 2.4 GiB used, 1.7 GiB available | `free -h`; host/guest-level snapshot, not app-only memory. |
| VM root filesystem | 30 GiB total, 23 GiB used, 5.7 GiB available (80%) | `df -h /`. |
| Hybrid scale 2→4 | 12.527 s | Time from `kubectl scale` to Deployment reporting four Ready replicas; returned to two afterward. |
| NodePort routes | `/` 200, `/login` 200, `/quiz` 302, `/health` 200 | `/quiz` 302 is expected authentication redirect; health reports DB connected. |
| Pod recreation persistence | Same pre-existing result ID 2 retrieved after deleting both Stage 4 Pods; DB row count remained 2 | This verifies persistence of existing data. No new quiz result was inserted in this test. |

The source HYB-05 record reports 209 MB disk usage and 50.9 MB content size on 2026-12-18. The current 51.2 MB containerd content-size observation is not the same metric as Docker's image disk-usage field. Do not treat these as a direct trend without matching the measurement method.
