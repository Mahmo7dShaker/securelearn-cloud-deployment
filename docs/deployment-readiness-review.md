# Deployment Plan Final Review and Readiness

**Review basis:** latest recorded project proposal, application workstream, stage plans, traceability matrix and team-role assignments.
**Outcome:** Stage 1 is application-only. Deployment configuration and plans are not deployment acceptance evidence.

## 1. Agreed stage structure

- **Stage 1 - Application:** Flask/PostgreSQL application, learning content, quiz workflow, scoring, result snapshots, tests and application handoff. No Ubuntu, VM or Nginx deployment.
- **Stage 2 - Docker:** Flask and PostgreSQL as two containers on one Docker network, with persistent database volume.
- **Stage 3 - Kubernetes:** Minikube, Flask Deployment with two replicas and Service, separate in-cluster PostgreSQL workload/internal Service, Pod self-healing and scale from two to four replicas.
- **Stage 4 - Hybrid:** Kubernetes-hosted Flask connects to PostgreSQL on a separately prepared Ubuntu VM database foundation; data remains after application Pod recreation.

## 2. Hybrid VM database foundation

The Ubuntu/PostgreSQL VM needed by Stage 4 is a separate infrastructure prerequisite, not Stage 1. Its setup, restricted network access, database contract and acceptance evidence are tracked in `docs/stages/vm-foundation.md` and `docs/vm-foundation-plan.md`.

## 3. Team ownership

- Amr Ayman: Primary Kubernetes Engineer and accountable owner of Stage 3.
- Sama Seraj: Kubernetes Assistant, supporting contributor working under Amr's technical direction.
- Amr reviews and integrates Sama's work and owns the final manifests, Stage 3 evidence and Stage 4 handoff.
- Other role owners remain role-based until the team confirms assignments.

## 4. Readiness by workstream

| Workstream | Current implementation/evidence | Remaining gate |
|---|---|---|
| Stage 1 - Application | Flask app, 15 modules, 32 questions, importer, unit/integrity tests; local checks documented; PR #2 open | Receiver reviews immutable revision, reproduces checks and records acceptance. Full manual accessibility review remains open. |
| Stage 2 - Docker | Dockerfile/Compose and handoff docs exist; assets are placeholders | Implement image and two-service Compose runtime; test network, DB connection and volume persistence. |
| Stage 3 - Kubernetes | Namespace, ConfigMap, Deployment and Service files exist as placeholders; no accepted in-cluster PostgreSQL workload | Amr finalizes workloads/services/secrets/probes; Sama supports assigned manifests/tests; verify in Minikube. |
| Hybrid VM database foundation | Ubuntu/PostgreSQL runbooks exist; no deployment evidence is recorded | Prepare VM, record actual address/resources, restrict access and verify DB connectivity from intended Hybrid network. |
| Stage 4 - Hybrid | Hybrid design and handoff docs exist; no cross-environment runtime evidence | Integrate the tested image/cluster with the separate VM database and verify persistence after Pod recreation. |

## 5. Acceptance evidence discipline

Required evidence paths are planned destinations, not test results. For each test record date/operator, source revision or image tag, environment, exact command/action, expected and actual result, pass/fail, evidence path and known limitations. Redact credentials and Secret values.

A stage is not Accepted solely because its YAML exists, an image builds, a Pod reaches Running, a local-only endpoint responds, or the sender reports success. The receiver/reviewer must verify the complete required workflow and record acceptance.

## 6. Evaluation readiness

The five proposal-defined measurement dimensions are documented in `docs/measurements.md`. No numeric result is asserted. All measurements remain Not measured until deployments are running and the same measurement protocol can be applied.

## 7. Final decision

**Application readiness:** local application checks pass; receiver acceptance remains pending.
**Deployment readiness:** Stage 2-4 and the Hybrid VM database foundation are planned/incomplete. No deployment acceptance is claimed.
**Next gate:** review and accept Stage 1 application handoff; implement and test Docker; then complete Kubernetes; prepare the Hybrid VM database foundation before Stage 4 integration.
