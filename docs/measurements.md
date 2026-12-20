# Measurements and Comparison

The Integration & Measurement Lead records measurements under controlled and documented conditions.

For every observation, record deployment model, date/time, machine resources, request/test scenario, number of repetitions, measured value, units and relevant notes. Compare only equivalent application operations and test conditions across VM, Containers, Kubernetes and Hybrid. Preserve raw observations and explain limitations; do not fabricate or infer measurements.

## Current observations — 2026-12-20

Environment: Stage 1 Linux VM, Ubuntu 26.04.1 LTS, kernel 7.0.0-38-generic, 4.1 GiB RAM, 2.0 GiB swap, 30 GiB root filesystem. PostgreSQL 18.6 and Nginx 1.28.3 are installed. The app directory is `/home/mahmoudshaker/SecureLearn`. Observations below describe the current VM only; they are not a cross-platform benchmark.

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