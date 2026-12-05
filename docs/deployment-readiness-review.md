# Deployment Plan Final Review and Readiness

**Review basis:** latest two-page SecureLearn proposal supplied on 2026-12-05, current repository deployment files, stage plans, traceability matrix, and team-role assignments confirmed in conversation.
**Review outcome:** deployment plans and evidence mapping are documented; implementation readiness is not the same as deployment acceptance.

## 1. Proposal alignment

The latest proposal defines:
- One cybersecurity-awareness web application with PostgreSQL as its data store.
- Seven contributors and six named responsibility areas; the Kubernetes workstream has a primary owner (Amr Ayman) and a supporting contributor (Sama Seraj), per the explicit team assignment.
- Stage 1: Ubuntu Server VM via VirtualBox, Flask behind Nginx accessible from host browser, PostgreSQL on the VM, repeatable setup documentation.
- Stage 2: Flask Docker image, Flask and PostgreSQL as two containers on one Docker network, volume preserving database data across container restarts.
- Stage 3: Minikube, Flask Deployment with two replicas and a Service, PostgreSQL as a separate in-cluster workload with an internal Service, Pod deletion/replacement self-healing demonstration, scale Flask from two to four replicas with one command, YAML stored in shared repository.
- Stage 4: PostgreSQL on the Stage 1 Ubuntu VM; containerized Flask as a Deployment on the Stage 3 cluster; connection to the VM database using its reachable IP; stored quiz data remains available after application Pods are deleted.
- Five comparison dimensions: service start-up time, disk space used, idle memory consumption, behaviour when the application is stopped, and effort required to run four copies of the application.

## 2. Team ownership decision

- Amr Ayman: Primary Kubernetes Engineer and accountable owner of Stage 3.
- Sama Seraj: Kubernetes Assistant, assigned contributor working under Amr's technical direction.
- Amr reviews and integrates Sama's changes and owns the final manifests, Stage 3 evidence, acceptance readiness, and Stage 4 handoff.
- Other role owners remain role-based in documentation until the team confirms their assignments; no unverified names have been assigned.

## 3. Database placement — critical stage distinction

- Stage 1: PostgreSQL runs on the Ubuntu VM selected for Stage 1.
- Stage 2: PostgreSQL runs as a separate Docker container alongside Flask, with a persistent volume.
- Stage 3: PostgreSQL runs as a separate workload inside Minikube and is exposed through an internal Kubernetes Service.
- Stage 4: Flask runs in Kubernetes but connects to PostgreSQL on the Stage 1 VM using the VM's reachable IP. The Stage 3 in-cluster database is not the Stage 4 database.

This distinction is reflected in docs/architecture.md, the Stage 3/4 plans, and the traceability matrix.

## 4. Readiness by stage

| Stage | Plan and criteria | Current repository implementation | Readiness/blocker before execution |
|---|---|---|---|
| Stage 1 — VM | Detailed plan and VM-01…VM-10 evidence map exist | Ubuntu and PostgreSQL runbooks exist; systemd example exists; Nginx config is still a placeholder | Finalize and validate Nginx server configuration; verify service account/path/environment instructions; capture actual VM details |
| Stage 2 — Docker | DOCKER-01…DOCKER-10 evidence map exists | Dockerfile and Compose files are placeholders | Finalize image build and two-service Compose design after accepted application handoff; validate volume persistence |
| Stage 3 — Kubernetes | K8S-01…K8S-10 proposal acceptance map exists; Amr/Sama split documented | Namespace, ConfigMap, Deployment, and Service files are placeholders; no PostgreSQL workload/service manifest exists | Amr must finalize Flask and PostgreSQL workloads/services, config and secrets; Sama supports assigned manifests/tests; validate in Minikube |
| Stage 4 — Hybrid | HYB-01…HYB-04 proposal acceptance map exists | Hybrid Deployment and architecture files are placeholders | Wait for accepted Stage 1 VM DB, Stage 2 image, and Stage 3 cluster; configure VM IP endpoint and verify network path/persistence |

## 5. Acceptance evidence discipline

The required evidence paths in docs/stages/ and docs/requirements-traceability-matrix.md are planned paths. They are not present test results until actual commands are run and outputs/screenshots are retained.

For every test, record date/operator, source revision or image tag, environment, exact command/action, expected result, actual result, pass/fail, evidence path, and known limitations. Redact credentials and Secret values.

A stage cannot be Accepted solely because:
- its YAML file exists;
- a Docker image builds;
- a Pod reaches Running;
- an app responds to a local-only request; or
- the sender reports success without receiver verification.

## 6. Evaluation readiness

The five proposal-defined measurement dimensions and collection rules are documented in docs/measurements.md. No numeric result has been invented. The comparison remains Not measured until all relevant deployments are running and the same measurement boundaries/protocol can be applied.

## 7. Final review decision

**Documentation:** Updated and internally cross-referenced for the four deployment models and proposal-defined acceptance criteria.
**Execution readiness:** Conditional. Stage 1 is blocked by the placeholder Nginx configuration; Stage 2–4 deployment artifacts remain placeholders and depend on the documented handoffs.
**Deployment acceptance:** None is newly claimed by this review.
**Next execution gate:** Finalize Stage 1 Nginx config and validate the VM runbook; proceed to Docker only after the application handoff is accepted; proceed to Kubernetes after the tested Docker image handoff; proceed to Hybrid after VM and Kubernetes handoffs are accepted.
