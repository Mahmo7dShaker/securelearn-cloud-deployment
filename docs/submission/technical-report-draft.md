# SecureLearn — CET322 Technical Report (Draft)

> **Submission status:** Draft for completion. The VM, Containers and Kubernetes implementations have runtime evidence. Stage 4 Hybrid is prepared but not yet deployed because PostgreSQL on the VM is loopback-only and requires administrator-authorized configuration. Do not submit this draft as a completed four-model comparison until the Hybrid section and final measurements are replaced with accepted evidence.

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
  K1 -. Stage 4 target .-> HDB[(PostgreSQL on Ubuntu VM)]
  K2 -. Stage 4 target .-> HDB
```

## 3. Deployment stages

### Stage 1 — Virtual machine

The primary deployment environment is an Ubuntu Linux guest VM. Nginx serves the application to the host browser and proxies requests to Gunicorn. PostgreSQL 18.6 runs on the same VM. On 20 December 2026, Windows-host requests to `/`, `/login`, `/static/style.css` and `/health` returned HTTP 200; `/health` reported the application and database connected. Database-backed Admin, LMS progress and content-import integration checks passed against disposable schemas.

A systemd service is active, but its current Gunicorn executable still points to an older virtual environment while its working directory points to the current repository. A repair script has been prepared but not applied because administrator authorization is unavailable. Restart/reboot evidence and formal approval of VMware as an alternative to the brief's VirtualBox requirement remain outstanding.

### Stage 2 — Containers

The application and PostgreSQL run as separate Docker containers connected through the Compose network. PostgreSQL data is stored in a named volume. A Linux VM recheck used isolated Compose projects and generated temporary credentials, then removed the temporary containers, networks and volumes. The application health endpoint returned HTTP 200 and reported database connectivity. A cold first-build-plus-readiness measurement was 24.926 seconds. A controlled application-container stop made the endpoint unavailable; starting the container restored HTTP 200.

### Stage 3 — Kubernetes

Minikube runs the Flask application as a Deployment with two replicas and exposes it through a Service. PostgreSQL runs as a separate Deployment with persistent storage for the Stage 3 model. On 20 December 2026, both Flask replicas and the PostgreSQL Pod were Ready. Scaling from two to four replicas reached 4/4 Ready in 7.988 seconds, then returned to two replicas. Scaling the application to zero made the endpoint unavailable; restoring two replicas brought the service back to HTTP 200. Existing evidence also records Pod replacement and PostgreSQL PVC persistence.

### Stage 4 — Hybrid

**Pending deployment and acceptance.** The intended architecture keeps the Flask image from Stage 2 running as two Kubernetes replicas, while PostgreSQL remains on the Ubuntu VM from Stage 1. The Kubernetes application must connect to the VM database using the VM IP address. A Kustomize overlay has been prepared and render-validated; it excludes the in-cluster PostgreSQL workload. The VM PostgreSQL listener currently binds only to `127.0.0.1:5432`, and a Pod-to-VM database-port test returned connection refused. A restricted PostgreSQL network configuration script is prepared, but has not been run. Stage 4 must not be described as working until authenticated SQL access, quiz persistence, Pod deletion and result retrieval from the VM database are demonstrated.

## 4. Comparison measurements

| Measure | VM | Containers | Kubernetes | Hybrid |
|---|---|---|---|---|
| Time to start service | Pending controlled measurement | 24.926 s (cold build + DB + readiness; not warm start) | 7.988 s (scale 2→4; not cold start) | Pending |
| Disk space used | VM root filesystem: 30 GiB total, 23 GiB used; repository ~82 MiB | Image/container/volume size: pending consistent measurement | Image/PVC/node footprint: pending consistent measurement | Pending |
| Memory used when idle | Pending controlled measurement | App 48.51 MiB; PostgreSQL 55 MiB (snapshot) | Flask Pods ~83.8 MiB and ~92.9 MiB (`memory.current`; metrics API unavailable) | Pending |
| Behaviour when application is stopped | Pending service stop/restart test | Endpoint unavailable while app container stopped; HTTP 200 after start | Endpoint unavailable at 0 replicas; HTTP 200 after scaling back to 2 | Pending |
| Effort to run four copies | Pending timed procedure | Pending timed procedure | Scale 2→4 reached Ready in 7.988 s | Pending |

**Measurement caveat:** These values are not a fully controlled benchmark. Docker's 24.926 seconds includes a cold image build, while Kubernetes' 7.988 seconds measures scaling an existing deployment. They must not be compared as equivalent startup operations. Repeat the measurements using a common cold/warm definition, a fixed idle stabilisation period, and a consistent memory/disk boundary after Hybrid is operational.

## 5. Problems encountered and resolutions

- A PostgreSQL password file had mode `664`; it was changed to `600` without reading or exposing its contents.
- The VM systemd unit uses an older virtual environment. A root-run repair script has been prepared but awaits administrator authorization.
- The VM PostgreSQL service listens on loopback only. The Hybrid overlay and a restricted network-configuration script are prepared, but the network change has not been applied.
- The Kubernetes Metrics API is unavailable; Pod memory was sampled directly from cgroup `memory.current` files and is labelled accordingly.
- The VM uses VMware, while the course brief specifies VirtualBox. Teaching-assistant approval of the accepted alternative must be recorded.

## 6. Contributions, references and AI-use statement

Complete the contribution table with actual member names, roles and evidence from repository history. Do not infer or fabricate individual contributions. Add each member's confidential peer evaluation separately.

**AI-use statement (edit to reflect actual use):** AI assistance was used to review code and deployment configuration, help troubleshoot issues, and draft documentation. Team members reviewed and tested the resulting changes and remain responsible for explaining all submitted work.

**References:** CET322 Introduction to Cloud Computing Course Project Brief (Academic Year 2026/2027); official Flask, Docker, Kubernetes, Minikube, PostgreSQL and Nginx documentation. Add exact versioned links and access dates before submission.
