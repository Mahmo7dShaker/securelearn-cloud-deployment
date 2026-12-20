# Stage 4 — Hybrid Deployment

**Status:** Planned; no cross-environment integration or acceptance evidence is recorded.
**Proposal source:** Updated SecureLearn proposal, Stage 4 description.

## Objective and topology

Run PostgreSQL on the Ubuntu VM prepared in Stage 1. Run the containerized Flask application as a Deployment on the Stage 3 Kubernetes cluster and connect to PostgreSQL using the VM's reachable IP address. Verify stored quiz data remains available after application Pods are deleted.

```mermaid
flowchart TB
    User[Browser / test client] --> SVC[Kubernetes Flask Service]
    SVC --> APP[Flask Deployment Pods]
    APP -->|VM reachable IP / PostgreSQL| VMDB[(PostgreSQL on Stage 1 Ubuntu VM)]
```

Stage 4 uses the Stage 1 VM PostgreSQL service. It does not use the in-cluster PostgreSQL Service from Stage 3. Do not run a second database for the Hybrid target unless an approved project change revises the proposal.

## Preconditions and handoffs

- Stage 1 VM and PostgreSQL are deployed and their actual reachable IP and connectivity details are recorded.
- Stage 2 Flask image is built and its exact tag/digest is known.
- Stage 3 Kubernetes cluster, Flask Deployment, and Service are available.
- Amr hands over the reviewed Stage 3 manifests and identifies the database environment-variable/Secret reference to change for Hybrid.
- Integration Lead verifies the network path before changing the workload configuration.
- Database credentials are supplied through an approved secure channel and stored in Kubernetes Secrets, never in YAML literals or Git.

## Proposal acceptance criteria and evidence

| ID | Proposal acceptance criterion | Verification | Required evidence |
|---|---|---|---|
| HYB-01 | PostgreSQL runs on the Ubuntu VM prepared in Stage 1 | Verify the Stage 1 PostgreSQL service and database identity | evidence/stage-4-hybrid/HYB-01-vm-database.txt |
| HYB-02 | Containerized Flask application runs as a Deployment on the Stage 3 Kubernetes cluster | Inspect Deployment, exact image tag, Pod readiness, and Service | evidence/stage-4-hybrid/HYB-02-flask-deployment.txt |
| HYB-03 | Flask connects to PostgreSQL using the VM's reachable IP address | Verify route/connectivity and confirm the Flask DB endpoint is the VM IP, not the Stage 3 internal DB Service | evidence/stage-4-hybrid/HYB-03-network.txt and HYB-03-database-endpoint.txt |
| HYB-04 | Stored quiz data remains available after application Pods are deleted | Create a synthetic quiz result, record its result ID, delete the Flask Pods, wait for Deployment replacements, then retrieve the same result and verify it remains in the VM database | evidence/stage-4-hybrid/HYB-04-pod-recreation-persistence.txt |

## Additional implementation and security records

These records support safe/reproducible operation; they do not add separate proposal acceptance criteria:
- Record the actual network route, Minikube driver, VM address, firewall rules, PostgreSQL listener and access policy.
- Restrict database access to the minimum required source path and PostgreSQL port.
- Record cluster context, namespace, image tag/digest, versions, and relevant resource configuration.
- Redact passwords, Secret values, tokens, and private keys from all evidence.
- Document any Minikube networking limitation or NAT/host routing workaround actually used.

Store evidence under evidence/stage-4-hybrid/. Do not expose PostgreSQL broadly to the network.

## Acceptance gate

Stage 4 is Accepted only when all four proposal criteria pass, evidence is retained, known limitations are documented, and the receiver records acceptance. The decisive persistence test must show that the same quiz result remains retrievable after application Pod deletion/recreation while PostgreSQL continues running on the Stage 1 VM.


## Current readiness check (2026-12-12)

- The Stage 1 VM PostgreSQL foundation is now provisioned and locally verified: PostgreSQL 18.6, database `securelearn_db`, application role `securelearn_app`, and all 14 repository SQL migrations applied. See `evidence/stage-1-vm/01-database-migrations-and-validation.md`.
- The VM guest address is `<vm-host-address>/24`, but PostgreSQL is not yet configured or proven reachable from the Kubernetes network. No broad network exposure has been enabled.
- Stage 3 has no running accepted cluster; its Minikube profile is stopped and its manifests remain placeholders.
- Stage 4 remains **Planned / Blocked** until Stage 1 network/security prerequisites and Stage 3 cluster deployment are accepted. Do not create a second database or expose PostgreSQL broadly to bypass these dependencies.
