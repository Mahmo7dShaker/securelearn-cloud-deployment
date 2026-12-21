# SecureLearn — Evidence & Measurement Audit
**Audit date:** 2026-12-21 (EET)
**Repository baseline:** `13d4bea8221d50ac898fd4cfb15a3dff25c4109a`
**Scope:** Four deployment models, Table 7 measurements, traceability and limitations.

## 1. Audit decision
The four models have current runtime evidence. The available evidence does **not** constitute a fully controlled, apples-to-apples benchmark. Table 7 is therefore completed transparently: measured observations are reported with their exact boundaries; non-comparable or missing values are labelled, not estimated. The project must not claim that the current timing values rank the four models.

## 2. Latest evidence register

| Model / metric | Latest usable observation | Source and method | Audit status |
|---|---|---|---|
| VM — app idle memory | 18,382,848 bytes = 17.53 MiB | 2026-12-21 08:28 EET; systemd service cgroup `MemoryCurrent` | Current snapshot; not normalized against other models |
| VM — disk | Root FS: 31,524,319,232 B total; 24,041,811,968 B used; 5,962,747,904 B available (81%). Repo: 76,216,896 B (72.68 MiB) | 2026-12-21 08:28 EET; `df -B1 /`, `du -sb .` | Valid, but host filesystem and repository are different boundaries |
| VM — startup observation | 0.066 s to first healthy response for temporary four-worker Gunicorn launch | Transient systemd unit loaded protected service environment; one run | Measured once; not cold VM boot or repeated persistent-service startup |
| VM — stop/recovery | 0.860 s from systemd Stop/Start sequence to first HTTP 200 health response | Controlled service test; PostgreSQL remained running; database connected | Measured once; full VM reboot not tested |
| VM — four copies | Four Gunicorn workers started in one app instance; 0.066 s to first healthy response | Transient systemd unit; one master and four workers | Does not represent four independent app deployments or operator effort; that criterion remains unmeasured |
| Containers — image footprint | Docker CLI image-list: app 210 MB; PostgreSQL 439 MB. Image-inspect content metadata: app 51,172,330 B; PostgreSQL 120,156,161 B | 2026-12-21 evidence snapshot; Docker CLI and inspect expose different size metrics | Report CLI displayed values only with method; do not mix with inspect metadata |
| Containers — app idle memory | 48.36–50.68 MiB (four app containers); DB 32.73 MiB | 2026-12-21 isolated Compose four-copy run; `docker stats` | Four-replica snapshot; not same date/idle protocol as other models |
| Containers — startup | 24.926 s | 2026-12-20 isolated Compose first build + DB startup + app readiness | Cold build-inclusive; **not** service start-only |
| Containers — four copies | 4 app containers healthy in 25.735 s | 2026-12-21 isolated Compose; image already present; fresh disposable DB initialization + migrations + readiness | Command-to-ready operational observation, not pure operator effort |
| Containers — stop/recovery | App stop caused HTTP 000; app start restored HTTP 200 | 2026-12-20 isolated Compose project; disposable DB and volume | Passed; application tier only |
| Kubernetes — app idle memory | Historical snapshot: 95.0 and 83.6 MiB. Latest read-only snapshot 08:28 EET: 95.41 and 83.47 MiB | cgroup `memory.current` inside two Stage 3 Flask Pods | Latest values used; metrics API unavailable; single snapshot |
| Kubernetes — replicas / self-healing | 2/2 baseline; selected Pod deletion caused Deployment replacement and returned to 2/2 Ready | K8S-07, 2026-12-20 | Passed |
| Kubernetes — scale | 2→4 Ready in 19.283 s | K8S-08 / MEAS snapshot, 2026-12-21 | Scale time only; not startup time |
| Kubernetes — stop/recovery | Scale 2→0 caused HTTP 000; restore 0→2 returned HTTP 200 | K8S recheck, 2026-12-20 | Passed; app tier only |
| Kubernetes — disk | Shared Minikube node storage; per-model allocation not isolated | Current Minikube image layers are shared | Not comparable / not measured per model |
| Hybrid — app idle memory | Latest read-only snapshot 08:28 EET: 88,203,264 B (84.07 MiB) and 87,113,728 B (83.07 MiB) | cgroup `memory.current` inside two Stage 4 Pods | Latest values used; single snapshot |
| Hybrid — DB size | 10 MB logical PostgreSQL database size | MEAS snapshot / HYB-06; PostgreSQL database-size query | Logical DB size, not VM disk use |
| Hybrid — scale | 2→4 Ready in 13.005 s | 2026-12-21 controlled follow-up | Scale time only; not startup time |
| Hybrid — stop/recovery | Scale 2→0: HTTP 000; restore 0→2: 12.812 s to two Ready Pods, HTTP 200 and DB connected | 2026-12-21 controlled follow-up | Passed; PostgreSQL stayed running |
| Hybrid — persistence | New Mobile Security result ID 3, score 33/100, retrieved after both app Pods were deleted and recreated | HYB-07, 2026-12-21 | Passed; not a database/VM failure test |
| Hybrid — disk | Shared app image in Minikube; VM DB logical size 10 MB | MEAS snapshot / HYB-06 | No isolated Hybrid disk footprint |

## 3. Comparability findings
1. **Startup:** 24.926 s is cold build + database startup + readiness. Kubernetes 19.283 s and Hybrid 13.005 s are scale 2→4. They are different operations and must never be ranked as startup values.
2. **Disk:** VM root filesystem, repository working tree, Docker CLI image footprint, Minikube shared image layers and PostgreSQL logical database size are different boundaries. A four-way disk ranking is not defensible from current evidence.
3. **Memory:** The latest VM and Pod values are point-in-time cgroup/service readings. Docker four-copy values came from a separate isolated run. Dates, replica counts and idle stabilization were not normalized. Show the values with boundaries; do not calculate a winner.
4. **Failure:** Docker and Kubernetes app-tier stop/recovery tests passed. Hybrid app-tier recovery and data persistence passed. VM systemd Stop/Start-to-healthy passed once in 0.860 s. None of these is a VM power-loss or database-server recovery test.
5. **Four copies:** Docker has a four-container command-to-ready observation (25.735 s); Kubernetes and Hybrid have 2→4 scale timings (19.283 s and 13.005 s). VM has a four-worker Gunicorn observation (0.066 s) in one application instance, not four independent app deployments. These workloads differ and do not form a standardized human-effort metric.

## 4. New read-only snapshot — 2026-12-21 08:28 EET
- VM services `securelearn`, `nginx`, `postgresql`: all active.
- VM service cgroup memory: 18,382,848 B (17.53 MiB).
- Root filesystem: 31,524,319,232 B total; 24,041,811,968 B used; 5,962,747,904 B available (81%).
- Repository working tree: 76,216,896 B (72.68 MiB).
- Stage 3: Flask 2/2 Ready; PostgreSQL 1/1 Ready.
- Stage 4: Flask 2/2 Ready.
- Stage 3 Pod memory: 100,040,704 B (95.41 MiB), 87,576,576 B (83.47 MiB).
- Stage 4 Pod memory: 88,203,264 B (84.07 MiB), 87,113,728 B (83.07 MiB).
- VM health request: HTTP 200, 0.071180 s. Hybrid health request: HTTP 200, 0.052990 s. These are request latencies, **not** service startup times.
- Snapshot commands were read-only; no workloads, replicas, services or database records were modified.

## 5. Safe follow-up and blocked measurements
- The VM systemd Stop/Start check has now been performed with interactive administrator authorization and passed once. Repeat runs and a full VM reboot test remain outstanding. Current session cannot safely perform privileged restart operations.
- Do not stop PostgreSQL to simulate failure; that would invalidate the Hybrid database and persistence baseline.
- A comparable four-model benchmark still requires a shared protocol: same app revision, resource allocation, idle interval, readiness probe, start definition, disk boundary, and at least three repetitions per timing. Record raw runs separately.
- Do not use Windows as the runtime measurement host in this session: Docker Engine did not report a usable server (0 CPUs / 0 memory), and Minikube is not installed on the Windows host. Linux VM remains the authoritative runtime environment.

## 6. Source index
- `evidence/measurements/MEAS-2026-12-21-four-model-runtime-snapshot.md`
- `evidence/repair-session/VM-RECHECK-2026-12-20.md`
- `evidence/repair-session/DOCKER-RECHECK-2026-12-20.md`
- `evidence/repair-session/K8S-RECHECK-2026-12-20.md`
- `evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md`
- `evidence/stage-3-kubernetes/K8S-07-self-healing.txt`, `K8S-08-scaling.txt`
- `evidence/stage-4-hybrid/HYB-06-current-linux-validation-2026-12-20.md`
- `evidence/stage-4-hybrid/HYB-07-quiz-persistence-after-pod-recreation-2026-12-21.md`

## 7. Submission blockers not solved by the measurement audit
- The course report asks for a screenshot for each of Stages 1–4. The repository currently contains screenshot images for Stage 2 only. Stage 1, Stage 3 and Stage 4 have dated textual evidence; HYB-07 references a Hybrid application screenshot, but the referenced image is not present in the current tracked evidence tree. Capture and add the missing screenshots before submission.
- The course project brief specifies VirtualBox for Stage 1. The deployed Ubuntu guest is VMware Workstation. Obtain explicit teaching-assistant approval for this equivalent platform or disclose the deviation; do not silently relabel it VirtualBox.
