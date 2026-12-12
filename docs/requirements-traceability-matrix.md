# Requirements Traceability Matrix

## Status definitions

- Implemented: present in the current application or repository.
- Tested: verification was executed and its result is retained.
- Accepted: the receiver/reviewer explicitly accepted the deliverable.
- In Progress / Planned: work is underway or not yet implemented.
- Not Verified: evidence is not available.

The stage requirements below follow the latest two-page SecureLearn proposal. Evidence paths are planned destinations, not proof that tests have run.

## Application requirements

| ID | Requirement | Implementation/source | Verification | Evidence | Status |
|---|---|---|---|---|---|
| APP-001 | Provide a cybersecurity-awareness web application | Flask application and templates | Route/integration tests | TEST_RESULTS.md | Tested |
| APP-002 | Provide learning content and quizzes | app/, content/ | Browser and route checks | TEST_RESULTS.md | Tested |
| APP-003 | Evaluate submissions automatically | app/routes/main.py, app/scoring.py | Unit/integration tests | TEST_RESULTS.md | Tested |
| APP-004 | Provide feedback and correct-answer review | Result templates/routes | Browser workflow | TEST_RESULTS.md | Tested |
| APP-005 | Store quiz results for later retrieval | PostgreSQL schema and result routes | Disposable DB integration test | TEST_RESULTS.md | Tested |
| APP-006 | Use synthetic quiz content and test records only | content/ and test data | Content/repository review | docs/application-review-and-reference.md | Implemented |

## Stage 1 - Application Development

| ID | Application criterion | Verification | Evidence | Status |
|---|---|---|---|---|
| APP-01 | Flask application and documented routes work | Local route and unit/integrity tests | `TEST_RESULTS.md` | Tested |
| APP-02 | Academy contains 15 modules | Validate source JSON and importer output | `TEST_RESULTS.md` | Tested |
| APP-03 | Quiz bank has 32 questions: 18 MCQ and 14 scenarios across 10 categories | Validate JSON, importer and active database counts | `TEST_RESULTS.md` | Tested |
| APP-04 | Topic quiz validates answers and scores server-side | Unit/integrity and disposable PostgreSQL integration tests | `TEST_RESULTS.md` | Tested |
| APP-05 | Historical result uses immutable submission snapshots | Snapshot integrity tests and database integration | `TEST_RESULTS.md` | Tested |
| APP-06 | Schema, seed and importer are repeatable | Disposable PostgreSQL validation | `TEST_RESULTS.md` | Tested |
| APP-07 | Runtime contract and application handoff are documented | Review application handoff | `docs/application-handoff.md` | Implemented |
| APP-08 | Receiver accepts application revision | Receiver reproduces checks and records decision | `docs/handoff_log.md` | Pending |

Stage 1 is application-only. VM/Ubuntu/Nginx configuration and deployment acceptance are not Stage 1 requirements.

## VM Database Foundation - Hybrid Prerequisite (Not a Numbered Stage)

| ID | Prerequisite | Verification | Evidence | Status |
|---|---|---|---|---|
| VMF-01 | Ubuntu VM boots and resources are recorded | Boot/reboot VM and inspect console/settings | `evidence/vm-foundation/VMF-01-boot.png` | Planned |
| VMF-02 | VM is reachable from intended Hybrid network | Record VM IP and test reachability | `evidence/vm-foundation/VMF-02-network.txt` | Planned |
| VMF-03 | PostgreSQL runs on the VM | Service status, local SQL connection and version | `evidence/vm-foundation/VMF-03-postgresql.txt` | Planned |
| VMF-04 | Database/user connection contract is recorded | Verify identity/settings; redact secrets | `evidence/vm-foundation/VMF-04-database-contract.md` | Planned |
| VMF-05 | Database access is restricted to required source/network | Inspect firewall and PostgreSQL access policy | `evidence/vm-foundation/VMF-05-network-policy.txt` | Planned |
| VMF-06 | Hybrid network can connect to PostgreSQL | Remote connectivity test from app network | `evidence/vm-foundation/VMF-06-connectivity.txt` | Planned |
| VMF-07 | Setup is reproducible | Another contributor follows VM foundation runbook | `evidence/vm-foundation/VMF-07-reproduction.md` | Planned |
## Stage 2 — Docker Containers

| ID | Proposal criterion | Verification | Evidence | Status |
|---|---|---|---|---|
| DOCKER-01 | Build Docker image for Flask application | Build using recorded source revision and tag | evidence/stage-2-docker/DOCKER-01-build.txt and image digest | Planned |
| DOCKER-02 | Run Flask and PostgreSQL as two containers | Compose up and inspect container status | evidence/stage-2-docker/DOCKER-02-containers.txt | Planned |
| DOCKER-03 | Place both containers on same Docker network | Inspect network attachments | evidence/stage-2-docker/DOCKER-03-network.txt | Planned |
| DOCKER-04 | Flask connects to PostgreSQL over shared network | Verify service DNS, app health and DB-backed request | evidence/stage-2-docker/DOCKER-04-connectivity.txt | Planned |
| DOCKER-05 | Database volume is attached | Inspect named volume mount and write test result | evidence/stage-2-docker/DOCKER-05-volume.txt | Planned |
| DOCKER-06 | Data survives container restart | Restart app and DB containers; retrieve same result | evidence/stage-2-docker/DOCKER-06-restart-persistence.txt | Planned |
| DOCKER-07 | Data survives database container recreation | Recreate DB container without deleting named volume; verify same result | evidence/stage-2-docker/DOCKER-07-recreation-persistence.txt | Planned |
| DOCKER-08 | Application and quiz workflow function in Docker | Access published endpoint, submit quiz, inspect result/history | evidence/stage-2-docker/DOCKER-08-workflow.png | Planned |
| DOCKER-09 | Build/start procedure is repeatable | Rebuild from documented command and source revision | evidence/stage-2-docker/DOCKER-09-reproduction.md | Planned |
| DOCKER-10 | Docker environment baseline recorded | Record Engine/image versions, limits, disk and idle memory | evidence/stage-2-docker/DOCKER-10-environment.md | Planned |

## Stage 3 — Kubernetes

| ID | Proposal criterion | Verification | Evidence | Status |
|---|---|---|---|---|
| K8S-01 | Use Minikube | minikube status, current kubectl context, node list | evidence/stage-3-kubernetes/K8S-01-cluster.txt | Planned |
| K8S-02 | Flask Deployment has two replicas | Verify desired/ready/available replicas equal two | evidence/stage-3-kubernetes/K8S-02-flask-replicas.txt | Planned |
| K8S-03 | Expose Flask through Kubernetes Service | Inspect selector/endpoints and access application through Minikube Service path | evidence/stage-3-kubernetes/K8S-03-flask-service.txt | Planned |
| K8S-04 | PostgreSQL is a separate in-cluster workload | Inspect DB Deployment/StatefulSet and Pod readiness | evidence/stage-3-kubernetes/K8S-04-postgres-workload.txt | Planned |
| K8S-05 | PostgreSQL has an internal Service for component communication | Inspect Service type/ports/endpoints | evidence/stage-3-kubernetes/K8S-05-postgres-service.txt | Planned |
| K8S-06 | Flask communicates with in-cluster PostgreSQL | Verify app health and DB-backed quiz read/write using in-cluster DNS | evidence/stage-3-kubernetes/K8S-06-incluster-db-connectivity.txt | Planned |
| K8S-07 | Demonstrate self-healing by deleting a Pod and observing its replacement | Delete one Flask Pod; observe replacement and restored replica readiness | evidence/stage-3-kubernetes/K8S-07-self-healing.txt | Planned |
| K8S-08 | Scale Flask from two to four replicas with one command | Capture one kubectl scale command and verify four ready replicas | evidence/stage-3-kubernetes/K8S-08-scaling.txt | Planned |
| K8S-09 | Keep Kubernetes YAML files in the shared repository | Verify tracked manifest paths and reviewed revision | evidence/stage-3-kubernetes/K8S-09-manifests-repository.txt and commit SHA | Planned |

## Stage 4 — Hybrid

| ID | Proposal criterion | Verification | Evidence | Status |
|---|---|---|---|---|
| HYB-01 | PostgreSQL runs on the separate Hybrid VM database foundation | Verify Hybrid VM database foundation service and database identity | evidence/stage-4-hybrid/HYB-01-vm-database.txt | Planned |
| HYB-02 | Containerized Flask runs as Deployment on Stage 3 Kubernetes cluster | Inspect Deployment, image tag and Pod readiness | evidence/stage-4-hybrid/HYB-02-flask-deployment.txt | Planned |
| HYB-03 | Flask connects to PostgreSQL using VM reachable IP | Verify route/connectivity and confirm DB endpoint is VM IP, not Stage 3 internal DB Service | evidence/stage-4-hybrid/HYB-03-network.txt | Planned |
| HYB-04 | Stored quiz data remains after application Pods are deleted | Create test result, delete Flask Pods, wait for replacements, retrieve same result and query VM DB | evidence/stage-4-hybrid/HYB-04-pod-recreation-persistence.txt | Planned |

## Project evaluation and comparison

| ID | Proposal-defined dimension | Verification method | Evidence | Status |
|---|---|---|---|---|
| MEAS-01 | Service start-up time | Time documented start action to successful readiness; repeat and retain raw timings | evidence/measurements/startup-times.csv | Not measured |
| MEAS-02 | Disk space used | Measure used disk space and state boundary for VM, Docker, and Kubernetes | evidence/measurements/disk-usage.csv | Not measured |
| MEAS-03 | Idle memory consumption | Measure after consistent idle stabilization; state host/guest/container/Pod boundary | evidence/measurements/idle-memory.csv | Not measured |
| MEAS-04 | Behaviour when application is stopped | Stop application workload and record endpoint, health, data state, and recovery | evidence/measurements/stop-behaviour.md | Not measured |
| MEAS-05 | Effort required to run four copies of application | Record commands, manual steps, elapsed operator time, copy unit, and constraints | evidence/measurements/four-copies-effort.csv | Not measured |

## Acceptance rule

A row may move to Tested only after verification is executed and output retained. A stage may move to Accepted only when all mandatory proposal criteria for that stage pass, evidence is linked, limitations are documented, and the receiver/reviewer explicitly records acceptance. Proposed evidence paths are not evidence until files exist and are reviewed.
