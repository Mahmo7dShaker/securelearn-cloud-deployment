# Requirements Traceability Matrix

## Status definitions

- Implemented: present in the current application or repository.
- Tested: verification was executed and its result is retained.
- Accepted: the receiver/reviewer explicitly accepted the deliverable.
- In Progress / Planned: work is underway or not yet implemented.
- Not Verified: evidence is not available.

The stage requirements below follow the SecureLearn project proposal. Evidence references must be checked against the actual retained artifacts; a planned path alone is not proof. Stage status is distinct from formal reviewer acceptance. The authoritative Linux VM and the current runtime evidence are recorded separately from historical snapshots.

## Application requirements

| ID | Requirement | Implementation/source | Verification | Evidence | Status |
|---|---|---|---|---|---|
| APP-001 | Provide a cybersecurity-awareness web application | Flask application and templates | Route/integration tests | TEST_RESULTS.md | Tested |
| APP-002 | Provide learning content and quizzes | app/, content/ | Browser and route checks | TEST_RESULTS.md | Tested |
| APP-003 | Evaluate submissions automatically | app/routes/main.py, app/scoring.py | Unit/integration tests | TEST_RESULTS.md | Tested |
| APP-004 | Provide feedback and correct-answer review | Result templates/routes | Browser workflow | TEST_RESULTS.md | Tested |
| APP-005 | Store quiz results for later retrieval | PostgreSQL schema and result routes | Disposable DB integration test | TEST_RESULTS.md | Tested |
| APP-006 | Use synthetic quiz content and test records only | content/ and test data | Content/repository review | docs/application-review-and-reference.md | Implemented |

## Stage 1 — Virtual Machine

| ID | Proposal criterion | Verification | Evidence | Status |
|---|---|---|---|---|
| VM-01 | Create and operate the Ubuntu Server virtual machine | Inspect guest OS, VM resources, network reachability and running services | evidence/stage-1-vm/00-vm-environment-inspection.md; evidence/repair-session/VM-RECHECK-2026-12-20.md | Tested |
| VM-02 | VM reachable from host | Inspect network mode and host reachability | evidence/stage-1-vm/00-vm-environment-inspection.md | Partially Verified |
| VM-03 | PostgreSQL runs on VM (same VM selected) | Service status, local SQL connection, version and migrations | evidence/stage-1-vm/01-database-migrations-and-validation.md | Tested |
| VM-04 | Flask runs and connects to PostgreSQL | Application test-client and DB connectivity checks; persistent service still requires verification | evidence/stage-1-vm/01-database-migrations-and-validation.md; evidence/stage-1-vm/02-disk-expansion-and-app-predeployment.md | Partially Verified |
| VM-05 | Nginx serves application to host browser | Verify Nginx reverse proxy and host-browser response | No accepted evidence retained | Not Verified |
| VM-06 | Quiz workflow works through Nginx | Submit quiz through host browser and inspect score/feedback | No accepted evidence retained | Not Verified |
| VM-07 | Result stored and retrievable | Verify /history and matching DB record through VM deployment | No accepted evidence retained | Not Verified |
| VM-08 | Installation steps are repeatable | Another contributor reproduces from runbook | deployment/vm/ubuntu-setup.md | In Progress |
| VM-09 | Service and VM restart behaviour verified | Restart service and reboot VM; repeat checks | evidence/measurements/MEAS-2026-12-21-vm-controlled-follow-up.md | Partially Verified — service Stop/Start passed once; full VM reboot not tested |
| VM-10 | Environment/resource baseline recorded | Capture VM allocation, OS and software versions | evidence/stage-1-vm/00-vm-environment-inspection.md | Partially Verified |

## Stage 1 — Current runtime note (2026-12-20)

The Linux VM is reachable from the Windows host. On 2026-12-20, `scripts/finalize_vm_service.sh` completed successfully: the systemd unit points to `/home/mahmoudshaker/SecureLearn`, Gunicorn is active, and application health reports database connected. Nginx and PostgreSQL are active; PostgreSQL accepts connections on the VM interface with the observed Minikube source restricted to `192.168.49.2/32`. See the repair-session evidence and the user's captured command output. The current VM is the single VM used for Stage 1 and the database component of Stage 4; no additional VM is required by this deployment design. Stage 1 is not accepted.

## Stage 2 — Docker Containers

| ID | Proposal criterion | Verification | Evidence | Status |
|---|---|---|---|---|
| DOCKER-01 | Build Docker image for Flask application | Build using recorded source revision and tag | evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md | Accepted |
| DOCKER-02 | Run Flask and PostgreSQL as two containers | Compose up and inspect container status | evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md | Accepted |
| DOCKER-03 | Place both containers on same Docker network | Inspect network attachments | evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md | Accepted |
| DOCKER-04 | Flask connects to PostgreSQL over shared network | Verify service DNS, app health and DB-backed request | evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md | Accepted |
| DOCKER-05 | Database volume is attached | Inspect named volume mount and write test result | evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md | Accepted |
| DOCKER-06 | Data survives container restart | Restart app and DB containers; retrieve same result | evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md | Accepted |
| DOCKER-07 | Data survives database container recreation | Recreate DB container without deleting named volume; verify same result | evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md | Accepted |
| DOCKER-08 | Application and quiz workflow function in Docker | Access published endpoint, submit quiz, inspect result/history | evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md | Accepted |
| DOCKER-09 | Build/start procedure is repeatable | Rebuild from documented command and source revision | evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md | Accepted |
| DOCKER-10 | Docker environment baseline recorded | Record Engine/image versions, limits, disk and idle memory | evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md | Accepted |

## Stage 3 — Kubernetes

| ID | Proposal criterion | Verification | Evidence | Status |
|---|---|---|---|---|
| K8S-01 | Use Minikube | minikube status, current kubectl context, node list | evidence/stage-3-kubernetes/K8S-01-cluster.txt | Passed |
| K8S-02 | Flask Deployment has two replicas | Verify desired/ready/available replicas equal two | evidence/stage-3-kubernetes/K8S-02-flask-replicas.txt | Passed |
| K8S-03 | Expose Flask through Kubernetes Service | Inspect selector/endpoints and access application through Minikube Service path | evidence/stage-3-kubernetes/K8S-03-flask-service.txt | Passed |
| K8S-04 | PostgreSQL is a separate in-cluster workload | Inspect DB Deployment/StatefulSet and Pod readiness | evidence/stage-3-kubernetes/K8S-04-postgres-workload.txt | Passed |
| K8S-05 | PostgreSQL has an internal Service for component communication | Inspect Service type/ports/endpoints | evidence/stage-3-kubernetes/K8S-05-postgres-service.txt | Passed |
| K8S-06 | Flask communicates with in-cluster PostgreSQL | Verify app health and DB-backed quiz read/write using in-cluster DNS | evidence/stage-3-kubernetes/K8S-06-incluster-db-connectivity.txt | Passed |
| K8S-07 | Demonstrate self-healing by deleting a Pod and observing its replacement | Delete one Flask Pod; observe replacement and restored replica readiness | evidence/stage-3-kubernetes/K8S-07-self-healing.txt | Passed |
| K8S-08 | Scale Flask from two to four replicas with one command | Capture one kubectl scale command and verify four ready replicas | evidence/stage-3-kubernetes/K8S-08-scaling.txt | Passed |
| K8S-09 | Keep Kubernetes YAML files in the shared repository | Verify tracked manifest paths and shared revision | evidence/stage-3-kubernetes/K8S-09-manifests-repository.txt | Passed |

Runtime verification on Minikube completed 2026-12-20: K8S-01 through K8S-08 passed. K8S-10 confirms persistence across Flask and PostgreSQL Pod recreation. K8S-11 records PostgreSQL 16.16 to 17.12 migration, restored data checks, and version alignment with Docker Compose. K8S-12 records authenticated admin/learner workflows, notifications, content import, and migration integration checks against a disposable database. K8S-09 is Passed: all required Kubernetes manifests are committed in the shared `main` revision.

## Stage 4 — Hybrid

| ID | Proposal criterion | Verification | Evidence | Status |
|---|---|---|---|---|
| HYB-01 | PostgreSQL runs on Ubuntu VM prepared in Stage 1 | Verify Stage 1 DB service and database identity | evidence/stage-4-hybrid/HYB-01-vm-database.txt | Planned |
| HYB-02 | Containerized Flask runs as Deployment on Stage 3 Kubernetes cluster | Inspect Deployment, image tag and Pod readiness | evidence/stage-4-hybrid/HYB-02-flask-deployment.txt | Planned |
| HYB-03 | Flask connects to PostgreSQL using VM reachable IP | Verify route/connectivity and confirm DB endpoint is VM IP, not Stage 3 internal DB Service | evidence/stage-4-hybrid/HYB-03-network.txt | Planned |
| HYB-04 | Stored quiz data remains after application Pods are deleted | Submit a new quiz result, delete both Flask Pods, wait for replacements, retrieve the same result from VM PostgreSQL | evidence/stage-4-hybrid/HYB-07-quiz-persistence-after-pod-recreation-2026-12-21.md | Tested — Passed |

## Project evaluation and comparison

| ID | Proposal-defined dimension | Verification method | Evidence | Status |
|---|---|---|---|---|
| MEAS-01 | Service start-up time | Time documented start action to successful readiness; repeat and retain raw timings | evidence/measurements/MEAS-2026-12-21-vm-controlled-follow-up.md | Partially measured — one VM four-worker launch reached first healthy response in 0.066 s; comparable repeated results remain open |
| MEAS-02 | Disk space used | Measure used disk space and state boundary for VM, Docker, and Kubernetes | evidence/measurements/disk-usage.csv | Not measured |
| MEAS-03 | Idle memory consumption | Measure after consistent idle stabilization; state host/guest/container/Pod boundary | evidence/measurements/idle-memory.csv | Not measured |
| MEAS-04 | Behaviour when application is stopped | Stop application workload and record endpoint, health, data state, and recovery | evidence/measurements/MEAS-2026-12-21-vm-controlled-follow-up.md and model-specific evidence | Partially measured — VM systemd Stop/Start-to-healthy passed once; full cross-model protocol remains open |
| MEAS-05 | Effort required to run four copies of application | Record commands, manual steps, elapsed operator time, copy unit, and constraints | evidence/measurements/four-copies-effort.csv | Not measured |

## Acceptance rule

A row may move to Tested only after verification is executed and output retained. A stage may move to Accepted only when all mandatory proposal criteria for that stage pass, evidence is linked, limitations are documented, and the receiver/reviewer explicitly records acceptance. Proposed evidence paths are not evidence until files exist and are reviewed.


## Repair-session status correction — 2026-12-20

This addendum supersedes earlier current-runtime notes that described Nginx as absent or the VM service as returning HTTP 502. The Linux VM currently has `securelearn`, Nginx and PostgreSQL active; Windows-host requests to `/health`, `/`, `/login` and `/static/style.css` returned HTTP 200. The app health endpoint reported database connected. Database-backed Admin, LMS progress and content-import integration checks passed against disposable schemas.

- **VM-02:** Host-to-VM reachability verified by Windows-host HTTP requests.
- **VM-03:** Existing PostgreSQL 18.6 service is active on the VM.
- **VM-04:** Current application health and database connectivity verified; systemd virtualenv mismatch remains open.
- **VM-05:** Nginx serves the app to the Windows host; HTTP 200 verified.
- **VM-06/VM-07:** Admin/LMS integration flows and persistence passed against disposable schemas. A full browser quiz submission against the deployed VM database and subsequent result retrieval still needs retained evidence.
- **VM-01:** Current Ubuntu VM environment and operation are documented; no separate hypervisor-approval task is tracked in the project execution plan.
- **VM-08:** Setup scripts/runbooks exist; clean-VM reproduction remains unverified.
- **VM-09:** The service Stop/Start-to-healthy check passed once in 0.860 s with HTTP 200 and database connected (see evidence/measurements/MEAS-2026-12-21-vm-controlled-follow-up.md). A full VM reboot test has not been recorded.

Stage 3 runtime was rechecked: 2/2 Flask Pods and 1/1 PostgreSQL Pod ready; scale 2→4 reached 4/4 in 7.988 seconds and was restored to 2/2; controlled scale-to-zero caused endpoint unavailability and recovery restored HTTP 200. Owner and Integration Lead acceptance remains pending.

Stage 4 overlay is prepared and render-validated, but PostgreSQL still listens on loopback only. The Pod-to-VM database connection is refused. Do not mark Hybrid Tested or Accepted until the restricted network rule, authenticated SQL test, quiz persistence after Pod recreation and evidence capture pass.


## Stage 4 current Linux verification — 2026-12-20

The original HYB-01 through HYB-05 evidence from 2026-12-18 is retained unchanged as historical source evidence. The current Linux validation is separately recorded in `evidence/stage-4-hybrid/HYB-06-current-linux-validation-2026-12-20.md`.

| ID | Current Linux verification | Status |
|---|---|---|
| HYB-01 | PostgreSQL 18.6 is active on the current Ubuntu VM at `192.168.73.128`; database `securelearn_db` | Tested |
| HYB-02 | `securelearn-web` Deployment runs two Ready replicas using `securelearn-web:stage2` in `securelearn-hybrid` | Tested |
| HYB-03 | Both Pods authenticate to PostgreSQL on the VM; NodePort `/health` returns HTTP 200 and DB connected | Tested |
| HYB-04 | Both Pods were deleted and recreated; new quiz result ID 3 remained retrievable from VM PostgreSQL. | Tested — Passed |
| HYB-05 | Current image content size, DB size, Pod memory, VM memory/disk and 2→4 scale time recorded in HYB-06 | Tested with measurement caveats |

The Deployment bypasses the image's automatic migration startup command because the current VM's legacy `schema_migrations` table has 14 rows but no checksum column and is owned by `postgres`. The application role cannot perform the image's automatic `ALTER TABLE`; the already-provisioned schema is used directly. The new quiz submission and retrieval after both Pods were recreated are now verified in HYB-07. Formal owner/receiver acceptance remains a separate sign-off item.
