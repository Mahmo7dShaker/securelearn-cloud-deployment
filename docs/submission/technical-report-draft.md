# SecureLearn — CET322 Technical Report (Superseded Draft)

> **Status:** Superseded by `technical-report-final.md` and `SecureLearn-CET322-Technical-Report-Final.pdf` (six pages, generated 2026-12-21). Retained as an audit trail; do not submit this draft. Measurement limitations and the remaining screenshot/platform-approval gaps are documented in `evidence-measurement-audit.md`.

## 1. Problem and users

SecureLearn is a small cybersecurity-awareness learning management service. Learners sign in, access structured courses and lessons, complete quizzes, review saved attempts and track course progress. Administrators manage learning content, quizzes, question banks and learner activity. The project uses this application to compare deployment models; additional application features are outside the cloud-computing assessment scope.

## 2. System architecture

The application uses Flask 3.1 and Gunicorn, with PostgreSQL accessed through psycopg 3. The browser interface is rendered with Jinja templates, HTML, CSS and vanilla JavaScript. The same application code is reused across all four deployment models.

```mermaid
flowchart TB
  U[Learner / Administrator Browser]
  U --> VM[Nginx on Ubuntu VM]
  VM --> VMA[Gunicorn + Flask]
  VMA --> VMP[(PostgreSQL on VM)]
  U --> DC[Docker Compose]
  DC --> DCA[Flask container]
  DCA --> DDB[(PostgreSQL container + named volume)]
  U --> KS[Kubernetes Service]
  KS --> K1[Flask Pod 1]
  KS --> K2[Flask Pod 2]
  K1 --> KDB[(Stage 3 PostgreSQL Pod + PVC)]
  K2 --> KDB
  K1 --> HDB[(PostgreSQL on Ubuntu VM)]
  K2 --> HDB
```

## 3. Deployment stages

### Stage 1 — Virtual machine

The primary deployment environment is an Ubuntu Linux guest VM. Nginx serves the application to the host browser and proxies requests to Gunicorn. PostgreSQL 18.6 runs on the same VM. On 20 December 2026, Windows-host requests to `/`, `/login`, `/static/style.css` and `/health` returned HTTP 200; `/health` reported the application and database connected. Database-backed Admin, LMS progress and content-import integration checks passed against disposable schemas.

The systemd service was corrected on 20 December 2026 and starts Gunicorn from the repository's active .venv with the correct working directory. On 21 December, the service, Nginx and PostgreSQL were active; local health returned HTTP 200 with database connected. Service cgroup memory was 17.6 MB. A controlled service startup timing and full VM reboot test have not yet been recorded.

### Stage 2 — Containers

The application and PostgreSQL run as separate Docker containers connected through the Compose network. PostgreSQL data is stored in a named volume. A Linux VM recheck used isolated Compose projects and generated temporary credentials, then removed the temporary containers, networks and volumes. The application health endpoint returned HTTP 200 and reported database connectivity. A cold first-build-plus-readiness measurement was 24.926 seconds. A controlled application-container stop made the endpoint unavailable; starting the container restored HTTP 200.

### Stage 3 — Kubernetes

Minikube runs the Flask application as a Deployment with two replicas and exposes it through a Service. PostgreSQL runs as a separate Deployment with persistent storage for the Stage 3 model. On 20 December 2026, both Flask replicas and the PostgreSQL Pod were Ready. Scaling from two to four replicas reached 4/4 Ready in 19.283 seconds during the 2026-12-21 re-verification, then returned to two replicas. The earlier 7.988-second result is retained as a historical observation. Scaling the application to zero made the endpoint unavailable; restoring two replicas brought the service back to HTTP 200. Existing evidence also records Pod replacement and PostgreSQL PVC persistence.

### Stage 4 — Hybrid

**Implemented and runtime-tested.** The Stage 2 Flask image runs as a two-replica Kubernetes Deployment, while PostgreSQL remains on the Stage 1 Ubuntu VM. The application connects to the VM database through its reachable VM IP. Both Pods authenticated to PostgreSQL, and the NodePort health endpoint returned HTTP 200 with application and database connected. A new Mobile Security quiz result (PostgreSQL ID 3) was submitted, then both application Pods were deleted and recreated; the same result remained retrievable after the replacement Pods became Ready. Evidence: evidence/stage-4-hybrid/HYB-06-current-linux-validation-2026-12-20.md and HYB-07-quiz-persistence-after-pod-recreation-2026-12-21.md.

## 4. Comparison measurements

The latest current-state measurements are documented in evidence/measurements/MEAS-2026-12-21-four-model-runtime-snapshot.md.

| Measure | VM | Containers | Kubernetes | Hybrid |
|---|---|---|---|---|
| Service start-up | Not measured; health request 0.819 s is not startup | Historical 24.926 s includes cold build + DB + readiness | 19.283 s is scale 2→4, not startup | 13.005 s is scale 2→4, not startup |
| Disk | Root 30 GiB; repo 76.1 MB | Docker image-list display: app 210 MB; PostgreSQL 439 MB | Same app image layers in Minikube; per-model disk not isolated | Same shared app image; VM database logical size 10 MB |
| Idle app memory | systemd cgroup 17.9 MB | Four Compose app replicas 48.36–50.68 MiB; temporary PostgreSQL 32.73 MiB | Flask Pods 95.0 MiB and 83.6 MiB | Flask Pods 88.7 MiB and 85.2 MiB |
| Application stop/recovery | Controlled service stop/restart not measured | Historical app-container stop/recovery passed | Historical scale-to-zero/recovery passed | App scale-to-zero returned HTTP 000; recovery to two Ready Pods took 12.812 s, returned HTTP 200 and retained result ID 3 |
| Four-copy operation (elapsed command-to-ready) | Not measured | Four Compose app replicas healthy in 25.735 s (fresh disposable DB + migrations) | Four Ready in 19.283 s (scale 2→4) | Four Ready in 13.005 s (scale 2→4) |

**Comparison limitation:** The recorded start/scale times and disk boundaries are not equivalent. Do not rank them as a controlled benchmark. The five required dimensions still need a common protocol, at least three repetitions where applicable, and documented operator actions. The Docker four-copy test used an already-present image and a fresh disposable database; Kubernetes and Hybrid timings were scale operations from two to four replicas, so these are not equivalent workloads. Missing values remain pending rather than estimated.

## 5. Problems encountered and resolutions

- A PostgreSQL password file had mode `664`; it was changed to `600` without reading or exposing its contents.
- The VM systemd unit initially referenced an older virtual environment; it was corrected on 20 December and verified active. A controlled startup-time experiment remains pending.
- The VM PostgreSQL service is reachable from the Minikube node through a restricted source allowlist. Both Hybrid Pods authenticate successfully; see HYB-06 and HYB-07.
- The Kubernetes Metrics API is unavailable; Pod memory was sampled directly from cgroup `memory.current` files and is labelled accordingly.

## 6. Contributions, references and AI-use statement

Complete the contribution table using the names and assigned roles in the approved project proposal, then verify actual completed work against repository history and retained evidence. Do not infer or fabricate individual contributions. Keep each member's confidential peer evaluation separate from the public repository.

**AI-use statement (edit to reflect actual use):** AI assistance was used to review code and deployment configuration, help troubleshoot issues, and draft documentation. Team members reviewed and tested the resulting changes and remain responsible for explaining all submitted work.

**References:** CET322 Introduction to Cloud Computing Course Project Brief (Academic Year 2026/2027); official Flask, Docker, Kubernetes, Minikube, PostgreSQL and Nginx documentation. Add exact versioned links and access dates before submission.
