# Stage 3 — Kubernetes Workstream

**Status:** Planned; current Kubernetes manifests are placeholders.
**Primary owner:** Amr Ayman — Kubernetes Engineer.
**Supporting contributor:** Sama Seraj — Kubernetes Assistant.

## Responsibility split

Amr owns Minikube, kubectl, Kubernetes architecture, shared manifests, Flask Deployment/Service, separate PostgreSQL in-cluster workload/internal Service, application-to-database connectivity, self-healing, scaling, final evidence, and Stage 4 handoff.

Sama works on assigned YAML/configuration tasks, manifest validation, Pod/Service inspection, assigned connectivity and scaling tests, evidence capture, and runbook updates. Amr reviews and integrates her changes. Amr remains the single accountable owner and approves the final Stage 3 baseline.

## Dependency

Prepare Minikube and generic YAML templates in parallel. Final Flask deployment depends on the accepted Container Engineer handoff: tested image tag/digest, image-loading method for Minikube, port, startup command, environment contract, health endpoint, and test evidence.

## Proposal target

- Minikube cluster.
- Flask Deployment with two replicas.
- Kubernetes Service exposing Flask.
- PostgreSQL as a separate in-cluster workload with an internal Service.
- Demonstrate self-healing by deleting a Pod and observing its replacement.
- Scale Flask from two to four replicas with one command.
- Maintain Kubernetes YAML files in the shared repository.

## Acceptance and evidence

Use docs/stages/stage-3-kubernetes.md and docs/requirements-traceability-matrix.md as the acceptance source of truth. Store evidence under evidence/stage-3-kubernetes/. A YAML file applying successfully is not by itself proof that the application/database workflow or self-healing/scaling works.

## Handoff to Stage 4

Amr, with Sama's support, hands the Integration Lead the reviewed manifest revision, cluster context, namespace, resource/service names, image tag/digest, Stage 3 PostgreSQL internal Service endpoint, application workflow results, self-healing/scaling evidence, and known issues. Explicitly identify that Stage 4 must switch Flask's DB endpoint to PostgreSQL on the Stage 1 VM.
