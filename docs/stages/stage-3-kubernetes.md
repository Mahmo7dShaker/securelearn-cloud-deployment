# Stage 3 — Kubernetes Deployment

**Status:** Planned; current manifests are placeholders and no cluster acceptance is recorded.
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

This diagram describes the target Stage 3 design. It does not represent a deployed cluster.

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


## Current VM / cluster readiness check (2026-12-12)

- The existing Minikube profile `minikube` is present but stopped. No running Kubernetes cluster is available for acceptance.
- The attempted separate acceptance profile could not be started because of the VM's resource constraints; only the incomplete temporary profile was removed. The existing stopped profile was preserved.
- Root filesystem has approximately 469 MB free (98% used) and memory is approximately 4.1 GiB. Do not start Minikube or pull images until storage and resource headroom are addressed.
- `deployment/kubernetes/namespace.yaml`, `configmap.yaml`, `deployment.yaml`, and `service.yaml` remain placeholders. They are not deployable or acceptance evidence.
- Stage 3 therefore remains **Planned / Blocked**, not Accepted. Resume only after Stage 2 receiver handoff, usable cluster capacity, real manifests, and evidence capture are available.
