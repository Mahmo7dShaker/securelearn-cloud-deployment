# Measurements and Comparison

The Integration & Measurement Lead records measurements under controlled and documented conditions.

For every observation, record deployment model, date/time, machine resources, request/test scenario, number of repetitions, measured value, units and relevant notes. Compare only equivalent application operations and test conditions across VM, Containers, Kubernetes and Hybrid. Preserve raw observations and explain limitations; do not fabricate or infer measurements.

## Historical observations — 2026-12-20 (superseded where noted below)

Environment: Stage 1 Linux VM, Ubuntu 26.04.1 LTS, kernel 7.0.0-38-generic, 4.1 GiB RAM, 2.0 GiB swap, 30 GiB root filesystem. PostgreSQL 18.6 and Nginx 1.28.3 are installed. Observations below describe the current VM only; they are not a cross-platform benchmark.

| ID | Dimension | Observation | Status / limitation |
|---|---|---|---|
| MEAS-01 | Service start-up time | Not measured. The systemd unit fails before Gunicorn starts because its WorkingDirectory points to a missing directory. No successful readiness timestamp exists. | Blocked pending systemd path correction and privileged restart. |
| MEAS-02 | Disk space used | SecureLearn project directory: 81 MiB. VM root filesystem: 30 GiB total, 20 GiB used, 8.9 GiB available (69% used). | Measured once on the VM; `du -sh` project directory and `df -h /`; not a Docker/Kubernetes comparison. |
| MEAS-03 | Idle memory consumption | Whole-VM snapshot: 4.1 GiB total, 1.5 GiB used, 167 MiB free, 2.6 GiB buff/cache, 2.5 GiB available; swap 116 KiB used of 2.0 GiB. | Measured once using `free -h`; not an app-only RSS measurement and the service was not healthy/idle. |
| MEAS-04 | Behaviour when application is stopped | No controlled stop test was run. At inspection time Gunicorn was not listening on 127.0.0.1:5000 and Nginx returned HTTP 502 for `/health`. | Observed failure state, not a stop/recovery experiment. Do not treat this as a measured stop-behaviour result. |
| MEAS-05 | Effort required to run four copies of application | Deployment exists in all four models; controlled operator-effort measurements remain to be captured. Kubernetes and Hybrid have recorded 2→4 scale times, but those elapsed times alone do not quantify operator effort. | Not yet measured consistently; record exact commands, manual steps, constraints and elapsed operator time for all four models. |

## Measurement controls and follow-up (historical notes)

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


## Stage 4 Hybrid Linux measurements — 2026-12-20 (supplemented by 2026-12-21)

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
| Pod recreation persistence | New result ID 3 retrieved after deleting and recreating both Stage 4 Pods | New Mobile Security attempt (#3, 33/100) was submitted on 2026-12-21 and retrieved from VM PostgreSQL after replacement; see HYB-07. |

The source HYB-05 record reports 209 MB disk usage and 50.9 MB content size on 2026-12-18. The current 51.2 MB containerd content-size observation is not the same metric as Docker's image disk-usage field. Do not treat these as a direct trend without matching the measurement method.


## Four-model runtime snapshot — 2026-12-21

The current read-only snapshot and its limitations are recorded in evidence/measurements/MEAS-2026-12-21-four-model-runtime-snapshot.md.

| Model | Current app memory | Disk observation | Start/scale observation | Stop/recovery |
|---|---:|---|---|---|
| VM | systemd service cgroup 18,718,720 bytes (~17.9 MiB) | VM root 31,524,319,232 bytes total; repository 76,140,652 bytes | One temporary four-worker Gunicorn launch: 0.066 s to first healthy response; not a cold VM boot or independent-copy benchmark | One systemd Stop/Start-to-healthy observation: 0.860 s; full VM reboot not measured |
| Containers | Four app replicas 49.26, 48.51, 50.68, 48.36 MiB; temporary DB 32.73 MiB | Docker image-list display: app 210 MB; PostgreSQL 439 MB. Inspect metadata differs; see evidence caveat. | Historical cold build + DB + readiness 24.926 s; not warm startup | Historical app stop/recovery passed; no current Compose app stack was running during 2026-12-21 snapshot |
| Kubernetes | 95.0 MiB and 83.6 MiB across two Flask Pods | Shared Minikube image securelearn-web:stage2; node storage not apportioned per model | Latest scale 2→4: 19.283 s (2026-12-21); prior 7.988 s retained as historical | Historical scale-to-zero and recovery passed |
| Hybrid | 88.7 MiB and 85.2 MiB across two Flask Pods | Same shared Minikube image; VM DB logical size 10 MB | Latest scale 2→4: 13.005 s (2026-12-21); prior 12.527 s retained as historical | Both-Pod recreation and new quiz persistence passed; 2→0 stopped app and returned HTTP 000, 0→2 recovered in 12.812 s with HTTP 200 and DB connected |

**Important:** The startup observations are not equivalent: Docker includes a cold build, while Kubernetes and Hybrid values are scale 2→4 timings. Disk boundaries also differ. Do not rank or combine these as a controlled benchmark.

### Remaining measurement work

1. Repeat VM service startup and Stop/Start-to-healthy measurements at least three times; separately record a full VM reboot test if required. Current VM values are single observations.
2. Run at least three repetitions of a common service start-to-HTTP-200 test for each model, without mixing cold build time with warm start time.
3. Define and measure a comparable disk boundary for each model.
4. Repeat idle memory after the same stabilisation interval and record the same process/container boundary.
5. Define four independent app instances for each model and record exact operator actions and elapsed operator time. Four Gunicorn workers in one VM application process are not four independent application deployments. Kubernetes/Hybrid scale timings and the Compose command-to-ready time are operational elapsed times, not a complete measure of human effort.
6. Record the exact environment and keep Stage 3/4 database state unchanged.

No missing values are estimated. The benchmark remains **partially measured**, not complete. The later VM controlled follow-up measured one temporary four-worker Gunicorn launch at 0.066 s to first successful health response and one persistent systemd Stop/Start recovery at 0.860 s. Both returned HTTP 200 with database connected. These single-run observations do not complete a repeated startup benchmark, full VM reboot test, or four-independent-copy operator-effort measurement. A temporary Docker Compose run brought four app replicas to healthy in 25.735 seconds; all four independently returned application ok and database connected. The temporary stack and database volume were removed. Four independent VM application copies and standardized operator effort remain unmeasured; the later four-worker Gunicorn test used the protected service environment but did not create four independent deployments. The 2026-12-21 controlled follow-up measured Stage 3 scale 2→4 at 19.283 s, Hybrid scale 2→4 at 13.005 s, and Hybrid application recovery 0→2 at 12.812 s. The Hybrid stop check returned HTTP 000 while replicas were zero, then HTTP 200 with database connected after recovery. PostgreSQL remained running; result ID 3 remained submitted.

## Read-only runtime refresh — 2026-12-21 08:28 EET

A further read-only snapshot is recorded in `evidence/measurements/MEAS-2026-12-21-0828-read-only-snapshot.md`.

- VM services `securelearn`, `nginx`, `postgresql`: active.
- VM service cgroup memory: 18,382,848 bytes (17.53 MiB).
- VM root filesystem: 31,524,319,232 bytes total; 24,041,811,968 bytes used; 5,962,747,904 bytes available (81%).
- Repository working tree: 76,216,896 bytes (72.68 MiB).
- Stage 3 Flask: 2/2 Ready; PostgreSQL: 1/1 Ready. Flask Pod memory: 95.41 and 83.47 MiB.
- Stage 4 Hybrid Flask: 2/2 Ready. Pod memory: 84.07 and 83.07 MiB.
- VM health request: HTTP 200 in 0.071180 s; Hybrid health request: HTTP 200 in 0.052990 s. These are request latencies, not startup times.

The snapshot is read-only and does not replace prior historical measurements. It is a single observation, not a normalized benchmark. See `docs/submission/evidence-measurement-audit.md` and `docs/submission/table-7-audited.md` for the final measurement interpretation and comparison.
