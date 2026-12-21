# SecureLearn
## CET322 — Technical Report
### One Service, Four Ways: Virtual Machine, Containers, Kubernetes and Hybrid

**Team project | Academic Year 2026/2027 | Evidence cut-off: 21 December 2026**

---

## 1. Problem and users

SecureLearn is a cybersecurity-awareness learning service. Learners sign in, study short awareness modules, complete quizzes, review submitted attempts and track learning progress. Administrators manage courses, questions, quizzes and learner activity. The service was selected as a compact web application with a database, allowing the team to study cloud deployment rather than application feature development.

**Project objective.** Deploy the same Flask application and PostgreSQL-backed service through four models—virtual machine, containers, Kubernetes and hybrid—and compare their operation using team-collected evidence. The comparison covers start-up, disk, idle memory, failure behaviour and the effort to run four application copies.

**Scope.** The application uses synthetic demonstration data. The project does not use real student or personal records. All experiments were conducted on team-controlled machines.

<div style="page-break-before: always;"></div>

## 2. System architecture

The same SecureLearn application is reused in all four models. The web tier is Flask 3.1 served by Gunicorn; PostgreSQL stores users, course content, quizzes and attempts. Nginx is the VM reverse proxy.

<svg xmlns="http://www.w3.org/2000/svg" width="720" height="380" viewBox="0 0 720 380">
<rect x="10" y="10" width="700" height="360" rx="12" fill="#f7f9fc" stroke="#64748b"/>
<text x="360" y="34" text-anchor="middle" font-size="18" font-weight="bold" fill="#172554">SecureLearn — Four Deployment Models</text>
<g font-family="Arial" font-size="12" fill="#0f172a" stroke="#334155" stroke-width="1.3">
<rect x="25" y="55" width="320" height="130" rx="8" fill="#e0f2fe"/><text x="185" y="75" text-anchor="middle" font-weight="bold" stroke="none">1. Virtual Machine</text>
<rect x="45" y="88" width="280" height="32" rx="5" fill="#fff"/><text x="185" y="108" text-anchor="middle" stroke="none">Nginx → Gunicorn / Flask</text>
<rect x="45" y="135" width="280" height="32" rx="5" fill="#fff"/><text x="185" y="155" text-anchor="middle" stroke="none">PostgreSQL on same Ubuntu VM</text>
<rect x="375" y="55" width="320" height="130" rx="8" fill="#dcfce7"/><text x="535" y="75" text-anchor="middle" font-weight="bold" stroke="none">2. Containers (Docker Compose)</text>
<rect x="395" y="88" width="280" height="32" rx="5" fill="#fff"/><text x="535" y="108" text-anchor="middle" stroke="none">Flask application container</text>
<rect x="395" y="135" width="280" height="32" rx="5" fill="#fff"/><text x="535" y="155" text-anchor="middle" stroke="none">PostgreSQL container + named volume</text>
<rect x="25" y="210" width="320" height="140" rx="8" fill="#fef3c7"/><text x="185" y="230" text-anchor="middle" font-weight="bold" stroke="none">3. Kubernetes (Minikube)</text>
<rect x="45" y="245" width="280" height="32" rx="5" fill="#fff"/><text x="185" y="265" text-anchor="middle" stroke="none">Service → Flask Deployment (2 Pods)</text>
<rect x="45" y="292" width="280" height="32" rx="5" fill="#fff"/><text x="185" y="312" text-anchor="middle" stroke="none">PostgreSQL Deployment + PVC</text>
<rect x="375" y="210" width="320" height="140" rx="8" fill="#ede9fe"/><text x="535" y="230" text-anchor="middle" font-weight="bold" stroke="none">4. Hybrid</text>
<rect x="395" y="245" width="280" height="32" rx="5" fill="#fff"/><text x="535" y="265" text-anchor="middle" stroke="none">Kubernetes Service → 2 Flask Pods</text>
<rect x="395" y="292" width="280" height="32" rx="5" fill="#fff"/><text x="535" y="312" text-anchor="middle" stroke="none">PostgreSQL on Ubuntu VM</text>
</g>
</svg>

**Placement rationale.** The VM model keeps the web and database services on one guest. Docker isolates the application and database in separate containers and persists database files in a named volume. Kubernetes manages application replicas through a Deployment and exposes them with a Service; its Stage 3 database uses persistent storage. Hybrid reuses the Stage 2 application image in Kubernetes while PostgreSQL remains on the Stage 1 VM, demonstrating application orchestration with an externally hosted database.

**Common application interface:** `GET /health` reports application and database connectivity. The same application routes and database-backed quiz workflow are used to verify the deployments.

<div style="page-break-before: always;"></div>

## 3. Deployment implementation and evidence

### Stage 1 — Virtual machine

The service runs on an Ubuntu 26.04.1 LTS guest under VMware Workstation. Nginx proxies host-browser requests to Gunicorn/Flask; PostgreSQL 18.6 runs on the VM. The 20 December recheck recorded the services active and host-side requests to `/`, `/login`, `/static/style.css` and `/health` returning HTTP 200. The health endpoint reported application `ok` and database `connected`. On 21 December at 08:28 EET, all three services remained active; the application service cgroup used 18,382,848 bytes (17.53 MiB).

**Platform confirmation:** the project owner confirmed VMware Workstation as the intended VM platform. The course brief names VirtualBox, so this is recorded as an owner-confirmed platform choice; teaching-assistant acceptance is not independently evidenced. A controlled systemd Stop/Start-to-healthy check subsequently passed once in **0.860 s**, returning HTTP 200 with database connected. A temporary four-worker Gunicorn launch reached its first healthy response in **0.066 s** using the protected service environment. These are single observations; a full VM reboot test and repeated benchmark remain outstanding. See evidence/measurements/MEAS-2026-12-21-vm-controlled-follow-up.md.

### Stage 2 — Containers

The Flask application and PostgreSQL run as separate Docker Compose services on a shared network. PostgreSQL data is held in a named volume. The 12 December main-branch acceptance verified the configured PostgreSQL 17.12 runtime, healthy application and database, HTTP 200 health/homepage responses, non-root application user and persistence after recreating both containers. The 20 December isolated Linux recheck again verified health and database connectivity. Stopping the application container caused the endpoint to return no HTTP response (HTTP 000); starting it restored HTTP 200.

A cold first-build + database startup + application readiness observation was **24.926 s**. It is not a warm service-start measurement. The four-copy run on 21 December brought four app containers to healthy in **25.735 s**, using an already-present image and a fresh disposable database with migrations. The temporary stack and volume were removed after the test.

### Stage 3 — Kubernetes

Minikube runs the Flask application as a Deployment with two replicas behind a Service. PostgreSQL runs as a separate Deployment with persistent storage. On 20 December, deleting one Flask Pod caused the Deployment to create a replacement and return to 2/2 Ready. On 21 December, scaling from two to four replicas reached 4/4 Ready in **19.283 s**; the deployment was restored to two replicas. Scaling the application to zero made the endpoint unavailable; restoring two replicas returned HTTP 200. The latest read-only memory snapshot recorded 95.41 MiB and 83.47 MiB for the two Flask Pods. Kubernetes Metrics API was unavailable, so memory was read from each container's cgroup.

<div style="page-break-before: always;"></div>

## 4. Hybrid deployment and verification

### Stage 4 — Hybrid

The Stage 2 image `securelearn-web:stage2` runs as a two-replica Kubernetes Deployment in namespace `securelearn-hybrid`. The Pods connect to PostgreSQL 18.6 on the Ubuntu VM through the VM's reachable interface. A Kubernetes NodePort exposes the application. Both Pods authenticated to the VM database; the health endpoint returned HTTP 200 with application `ok` and database `connected`.

**Persistence test (HYB-07, 21 December 2026).** A new Mobile Security quiz was submitted and appeared as attempt **#3**, score **33/100**, PostgreSQL result ID **3**. Both Hybrid application Pods were then deleted and recreated. After the replacement Pods became Ready, the same result ID 3 was retrieved from PostgreSQL. This verifies that the submitted result did not depend on either application's Pod lifetime. PostgreSQL itself remained running during the test; this is not a database-server or VM-failure test.

**Scaling and recovery.** Scaling from two to four Hybrid Pods reached 4/4 Ready in **13.005 s**. A separate app-tier stop test scaled the Deployment from two to zero, producing HTTP 000; recovery to two Ready Pods took **12.812 s**, after which the endpoint returned HTTP 200 and database connectivity was restored. PostgreSQL remained online throughout.

**Latest read-only state (21 December, 08:28 EET):** Stage 3 was 2/2 Flask Pods and 1/1 PostgreSQL Pod Ready; Hybrid was 2/2 Flask Pods Ready. Hybrid Pod memory was 84.07 MiB and 83.07 MiB.

<div style="page-break-before: always;"></div>

## 5. Comparison — Table 7

| Measure | VM | Containers | Kubernetes | Hybrid |
|---|---|---|---|---|
| **Time to start service** | One temporary four-worker Gunicorn launch: 0.066 s to first healthy response; single run, not cold VM boot | 24.926 s cold build + DB + readiness; not start-only | Not measured; 19.283 s is scale 2→4 | Not measured; 13.005 s is scale 2→4 |
| **Disk space used** | Root FS 30 GiB total, 22.39 GiB used (81%); repository 72.68 MiB | Docker CLI image-list: app 210 MB; PostgreSQL 439 MB | Shared Minikube node storage; per-model allocation not isolated | Shared Minikube app image; PostgreSQL logical DB 10 MB |
| **Idle memory** | Service cgroup 17.53 MiB | App containers 48.36–50.68 MiB each; DB 32.73 MiB | Flask Pods 95.41 and 83.47 MiB | Flask Pods 84.07 and 83.07 MiB |
| **Application stopped** | Systemd Stop/Start-to-healthy: 0.860 s (one run), HTTP 200 and DB connected; full VM reboot not tested | Stop → HTTP 000; start → HTTP 200 | Scale 2→0 → HTTP 000; restore → HTTP 200 | Scale 2→0 → HTTP 000; restore in 12.812 s, HTTP 200; result ID 3 retained |
| **Effort to run four copies** | Four Gunicorn workers in one application instance; not four independent app deployments. Independent-copy/operator effort not measured | One Compose operation; 4 healthy in 25.735 s with DB initialization and migrations | One scale command; 4/4 Ready in 19.283 s from 2 | One scale command; 4/4 Ready in 13.005 s from 2 |

**Measurement interpretation.** The values are observations from different dates and procedures, not a controlled benchmark. The Docker 24.926 s includes a cold image build and database initialization; Kubernetes 19.283 s and Hybrid 13.005 s are scale 2→4 operations. They cannot be ranked as service start-up times. The four-copy timings also differ in initial state and database work, so they describe operational procedures rather than a standardized human-effort score. Disk measurements use different boundaries and cannot support a four-way ranking. Memory values are single snapshots without a fully normalized idle interval. Missing values remain explicitly unmeasured.

<div style="page-break-before: always;"></div>

## 6. Problems, contributions and references

### Problems encountered and resolutions

- **VM service configuration:** the systemd unit initially referenced an older virtual environment. It was corrected and verified active; the current service, Nginx and PostgreSQL were active in the latest snapshot. A controlled Stop/Start-to-healthy check passed once in 0.860 s; a full VM reboot test and repeated timing runs remain pending.
- **Hybrid database reachability:** PostgreSQL initially listened only on loopback. The VM database was configured for the restricted Minikube source, and authenticated SQL plus health checks from both Hybrid Pods passed. Secrets were kept out of Git.
- **Kubernetes memory metrics:** the Metrics API was unavailable. Pod memory was sampled directly from cgroup `memory.current` and labelled as a point-in-time snapshot.
- **Measurement comparability:** historical timings used different operations and storage metrics. They are retained with explicit boundaries rather than presented as a ranking.

### Individual contributions

The approved proposal lists six members: Mahmoud Wajih, Amr, Mohamed Essam Mohamed, Yousif Alaa, Mahmoud Ahmed Abohany and Mohamed Mahmoud Ramzy. Existing handoff records identify Amr as Kubernetes Engineer and Yousif Alaa as Container Engineer. The proposal does not explicitly pair the other role descriptions with names. Individual completed contributions and member confirmations must therefore be verified in the separate contribution statement; they are not inferred from roster order or commit counts.

### AI-use statement

AI assistance was used to support code/configuration review, troubleshooting, evidence organization and drafting of technical documentation. Team members must review the final artifacts, verify every measurement against retained evidence, and be able to explain all submitted code and deployment decisions. This declaration must be amended if it does not accurately describe the team's actual use.

### References

1. SUTech CET322 Instructors. *CET322 Introduction to Cloud Computing — Course Project: One Service, Four Ways*, Academic Year 2026/2027, pp. 1–10 (project requirements, deliverables, Table 6, Table 7 and AI-use rules).
2. Docker documentation, https://docs.docker.com/ (accessed 21 Dec 2026).
3. Kubernetes documentation, https://kubernetes.io/docs/ (accessed 21 Dec 2026).
4. Minikube documentation, https://minikube.sigs.k8s.io/docs/ (accessed 21 Dec 2026).
5. PostgreSQL documentation, https://www.postgresql.org/docs/ (accessed 21 Dec 2026).
6. Nginx documentation, https://nginx.org/en/docs/ (accessed 21 Dec 2026).
7. Flask documentation, https://flask.palletsprojects.com/ (accessed 21 Dec 2026).

**Screenshot evidence:** Browser screenshots for the live VM, Kubernetes and Hybrid application deployments were captured on 21 December 2026 and added under each stage's `screenshots/` directory. Existing Docker screenshots remain under `evidence/stage-2-docker/سكرينات/`. The screenshots complement, and do not replace, the dated text evidence and health/database checks.
