# Stage 3 — Kubernetes Deployment

**Status:** Runtime deployed and tested on Minikube; K8S-01 through K8S-08, K8S-10, and K8S-11 passed; K8S-09 passed: all manifests are committed in the shared `main` revision.
**Proposal source:** Latest SecureLearn proposal, Stage 3 description.
**Primary owner:** Amr Ayman.
**Supporting contributor:** Sama Seraj.

## Objective and topology

Use Minikube to run the Flask application as a Kubernetes Deployment with two replicas and expose it through a Kubernetes Service. PostgreSQL must be available as a separate in-cluster workload and internal Service so the two components communicate inside the cluster. Demonstrate self-healing by deleting a Pod and observing its replacement. Scale the Flask application from two to four replicas with one command. Keep the YAML files in the shared repository.

```mermaid
flowchart TB
    User[Browser / local test client] --> Access[Minikube Service access]
    Access --> SVC[Kubernetes Service: Flask]
    SVC --> F1[Flask Pod 1]
    SVC --> F2[Flask Pod 2]
    F1 -->|in-cluster DNS| DBSVC[PostgreSQL Internal Service]
    F2 -->|in-cluster DNS| DBSVC
    DBSVC --> DB[(PostgreSQL Pod / workload)]
```

This diagram represents the verified Stage 3 deployment topology.

## Ownership and work split

### Amr Ayman — Primary Kubernetes Engineer

Amr owns the Stage 3 result and final repository baseline:
- Minikube and kubectl setup/context.
- Namespace, Deployment, Service, ConfigMap/Secret references, probes, and resource configuration.
- Flask Deployment with two replicas and application Service.
- Separate PostgreSQL in-cluster workload and internal Service.
- Application-to-database service DNS and connection configuration.
- Self-healing and scaling demonstrations.
- Review/integration of Sama's changes, final debugging, acceptance evidence, and Stage 4 handoff.

### Sama Seraj — Kubernetes Assistant

Sama works on assigned tasks under Amr's technical direction:
- Draft or implement assigned Kubernetes YAML files in reviewable changes.
- Validate syntax/schema and inspect Pod/Service status.
- Execute assigned connectivity, Pod replacement, and scaling tests.
- Capture logs, command outputs, screenshots, and update assigned runbook sections.
- Report reproducible failures and submit changes to Amr for review.

Amr approves and integrates all changes. Sama is a supporting contributor, not a parallel Stage 3 owner.

## Preconditions

- Stage 2 image handoff is accepted and identifies exact image tag/digest and Minikube image-loading method.
- Image starts with the documented port and environment contract.
- PostgreSQL is configured as a separate workload and internal Service.
- Document the selected Stage 3 database storage arrangement and limitations. The proposal does not explicitly require a separate database-persistence demonstration in Stage 3.
- Credentials are supplied through Kubernetes Secret references; do not commit secret values.
- Stage 3 PostgreSQL is for this deployment stage only. Stage 4 changes the Flask database endpoint to PostgreSQL on the Stage 1 VM.

## Proposal acceptance criteria and evidence

| ID | Proposal acceptance criterion | Verification | Required evidence |
|---|---|---|---|
| K8S-01 | Minikube is used for the deployment | minikube status; kubectl config current-context; kubectl get nodes -o wide | evidence/stage-3-kubernetes/K8S-01-cluster.txt |
| K8S-02 | Flask runs as a Deployment with two replicas | Verify desired/ready/available replicas equal 2 | K8S-02-flask-replicas.txt |
| K8S-03 | Flask is exposed through a Kubernetes Service | Inspect Service selector/endpoints and access app through Minikube Service path | K8S-03-flask-service.txt |
| K8S-04 | PostgreSQL runs as a separate in-cluster workload | Inspect DB Deployment/StatefulSet and Pod readiness | K8S-04-postgres-workload.txt |
| K8S-05 | PostgreSQL is exposed through an internal Service for component communication | Inspect Service type/ports/endpoints; verify Flask connects using in-cluster DNS | K8S-05-postgres-service.txt and K8S-06-incluster-db-connectivity.txt |
| K8S-06 | Self-healing is demonstrated by deleting a Pod and observing its replacement | Record Pod name, delete one Flask Pod, watch replacement, verify desired replicas/readiness restored | K8S-07-self-healing.txt |
| K8S-07 | Flask scales from two to four replicas with one command | Capture kubectl scale deployment/<flask-deployment> --replicas=4; verify four ready replicas | K8S-08-scaling.txt |
| K8S-08 | Kubernetes YAML files are maintained in the shared repository | Verify tracked manifests and reviewed revision | K8S-09-manifests-repository.txt |

## Operational records (not separate proposal acceptance criteria)

- Record Stage 3 database storage arrangement and limitations.
- Record Minikube driver/version, Kubernetes version, node resources, image tag, and workload resource settings.
- Record exact application/database workflow verification and known issues.

## Evidence rules

Capture exact command, full relevant output, date/operator, cluster context, namespace, application image tag/digest, and pass/fail result. Redact Secret data. Store evidence under evidence/stage-3-kubernetes/. Do not use screenshots alone when command output or YAML can establish the condition more precisely.

## Handoff to Stage 4

Amr, with Sama's support, hands the Integration & Measurement Lead:
- Reviewed manifest paths and exact revision.
- Minikube context, namespace, resource names, and Service access details.
- Exact tested Flask image tag/digest.
- Stage 3 PostgreSQL internal Service name/port and explicit statement that Stage 4 must switch the Flask database endpoint to the Stage 1 VM.
- Replica, Service, self-healing, scaling, and application workflow evidence.
- Known issues and cleanup/recovery instructions.

## Acceptance gate

Stage 3 is Accepted only when all proposal criteria above pass, Amr reviews the integrated baseline, evidence is complete, and the Integration Lead accepts the Kubernetes handoff. Do not mark Stage 3 Accepted merely because manifests apply successfully.


## Historical VM / cluster readiness check (2026-12-12)

The following was the recorded state on 2026-12-12 and is retained as historical context: Minikube was stopped, the VM had approximately 469 MB free disk space (98% used), and memory was approximately 4.1 GiB. The old note that the manifests were placeholders has been superseded by the 2026-12-20 integration update below.

## Runtime integration and acceptance update (2026-12-20)

The Kubernetes resources were deployed to the existing Minikube profile using the Docker driver (Kubernetes v1.37.0). The Flask image `securelearn-web:stage2` was rebuilt from this repository and loaded into Minikube. Tested image ID: `sha256:7cff0f07d3d7545e266e47996390e2854e0208358499f2966a7e57cfb10c705c`. PostgreSQL 17.12 (postgres:17-alpine) was deployed with a 2 GiB PVC (postgres-pvc-v17). Existing PostgreSQL 16.16 data was backed up and restored into PostgreSQL 17.12; 14 migration records and existing user, quiz-result, and answer counts were verified before switching the application service. The Flask Deployment uses two replicas and waits for a successful SQL query through an initContainer before running migrations. PostgreSQL uses an ownership-fix initContainer for its mounted data directory and an SQL readiness probe; this addressed a permission mismatch discovered during the first PVC restart test.

**Verified results:**
- K8S-01: Minikube context and Ready node verified.
- K8S-02: Flask Deployment desired/ready/available replicas = 2/2/2.
- K8S-03: Flask NodePort Service and endpoints verified; `GET /health` returned HTTP 200.
- K8S-04: PostgreSQL Deployment and Pod Ready (1/1).
- K8S-05: PostgreSQL ClusterIP Service has a ready endpoint on port 5432.
- K8S-06: Health response returned `{"application":"ok","database":"connected"}`. A signed-in quiz submission completed and PostgreSQL stored the result and all three answer rows. CSRF/tampered-snapshot checks in the smoke workflow also passed.
- K8S-07: One Flask Pod was deleted; its replacement became Ready and the Deployment returned to 2/2.
- K8S-08: Flask scaled from 2 to 4 Ready replicas and was restored to 2 Ready replicas.
- PVC persistence: a temporary marker survived Flask Pod recreation and PostgreSQL Pod recreation using the same Bound PVC. The marker was removed after the test.

Evidence files are stored under `evidence/stage-3-kubernetes/`, including K8S-01 through K8S-12 outputs. No Secret values were written to evidence.

**K8S-12:** Admin/role, learner progress, notifications, content import/idempotency, and migration integration checks passed against a disposable PostgreSQL database.

**Remaining:** K8S-09 is Passed: all Kubernetes manifests are tracked in the shared `main` revision. Final Stage 3 owner/integration-lead acceptance remains a separate review decision.

**Environment note:** The test used the Linux VM's existing Minikube profile. The Windows host did not have a running Docker Desktop Kubernetes cluster; that does not affect the Minikube runtime evidence captured on the Linux VM.

**Known limitations:** PostgreSQL is a single replica; the 2 GiB PVC uses Minikube's default `standard` storage class and is not a backup/HA solution. Secret values are Kubernetes Secret objects but production-grade at-rest encryption/RBAC hardening was not assessed. Stage 4 Hybrid remains out of scope.

**Windows browser access:** the Minikube Docker-bridge NodePort is reachable from the Linux VM but not directly from the Windows host. A temporary port-forward was started on the VM host-only address <vm-host-address>:8080; Windows HTTP verification returned 200. For a manual browser walkthrough, run the port-forward command in the Kubernetes runbook and open http://<vm-host-address>:8080. The visual browser walkthrough remains a user-side check.


## Scale re-verification — 2026-12-21

The Stage 3 Flask Deployment was scaled from two to four replicas. Four replicas reached Ready in 19.283 seconds; the Deployment was then restored to two Ready replicas. This is an elapsed scale-operation measurement, not a cold application startup time or a measure of human operator effort. The NodePort health endpoint was checked after restoration as part of the combined Stage 3/Stage 4 measurement run.
