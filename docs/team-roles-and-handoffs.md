# Team Roles and Handoff Responsibilities

## Team structure

The current approved proposal lists seven contributors. The work is organized into six core workstreams; the Kubernetes workstream has a primary owner and a supporting contributor.

## Team Lead — Mahmoud Wajih

- Plans and coordinates the project.
- Organizes weekly team meetings.
- Maintains the shared repository and project task visibility.
- Coordinates stakeholder/teaching-assistant communication where required by the proposal.
- Tracks dependencies, handoff acceptance, blockers, and evidence completeness.
- Does not accept a deployment stage solely on the sender's report.

## Application Developer — role owner to be confirmed

- Develops the Flask application code.
- Implements the data-store integration required by the service.
- Maintains application runtime contract, content, schema/seed, and local tests.
- Hands the runnable application revision to VM and Container workstreams.
- Supports Kubernetes integration when application-level issues are identified.

## VM Engineer — role owner to be confirmed

- Prepares the separate Hybrid VM database foundation; this workstream is not Stage 1.
- Installs/configures PostgreSQL and restricts network access for the Hybrid VM database foundation.
- Records actual VM resources, network mode, and reachable address.
- Maintains the separate database VM required by Stage 4 Hybrid.
- Supplies a verified database connectivity contract to the Integration Lead.

## Container Engineer — role owner to be confirmed

- Handles Stage 2.
- Prepares the Dockerfile and builds the Flask application image.
- Configures Flask and PostgreSQL as two containers on the same Docker network.
- Configures persistent database storage through a volume.
- Tests restart persistence and hands the exact image tag/digest and runtime contract to the Kubernetes workstream.

## Kubernetes Engineer — Amr Ayman (Primary Owner)

Amr is the single accountable owner for Stage 3 Kubernetes delivery.

- Prepares and manages Minikube and kubectl.
- Owns Kubernetes architecture choices and the shared Kubernetes YAML files.
- Deploys the Flask application as a Deployment with two replicas and exposes it through a Kubernetes Service.
- Deploys PostgreSQL as a separate in-cluster workload with an internal Service for application-to-database communication.
- Owns configuration, Secrets, service discovery, health checks, and workload readiness.
- Demonstrates Pod self-healing by deleting a Pod and observing its replacement.
- Demonstrates scaling from two to four application replicas with one command.
- Reviews and integrates the Kubernetes work produced by the supporting contributor.
- Owns final Stage 3 troubleshooting, evidence completeness, and technical handoff to Stage 4.

## Kubernetes Assistant — Sama Seraj (Supporting Contributor)

Sama works directly with Amr within the Kubernetes workstream. She is not a second independent owner of Stage 3.

- Helps prepare and review Kubernetes YAML files under Amr's direction.
- Implements assigned manifests or configuration tasks in a separate, reviewable change.
- Helps validate Minikube readiness, namespace, Deployments, Services, and Pod status.
- Runs assigned tests for replica readiness, internal PostgreSQL connectivity, Pod replacement, and scaling.
- Captures command output, logs, screenshots, and test evidence using the agreed evidence naming.
- Investigates and reports errors with reproduction steps and relevant logs.
- Updates assigned Kubernetes runbook sections and records known limitations.
- Submits changes to Amr for review; Amr approves and integrates them into the Stage 3 baseline.

**Ownership boundary:** Amr remains accountable for the final manifests, cluster state, stage acceptance evidence, and Kubernetes-to-Hybrid handoff. Sama's assigned deliverables must be reviewed and accepted by Amr before they are treated as part of the stage baseline.

## Integration & Measurement Lead — role owner to be confirmed

- Handles Stage 4 Hybrid integration.
- Prepares the cross-stage test matrix and measurement sheet early.
- Verifies Minikube-to-VM reachability with the VM Engineer.
- Connects the Stage 3 Kubernetes-hosted Flask application to PostgreSQL on the Hybrid VM database foundation.
- Verifies stored quiz data remains available after application Pods are deleted/recreated.
- Collects the proposal-defined comparison measurements across all four deployment models.
- Produces the evidence-based comparison and documents environmental limitations.

## Shared responsibilities

All seven contributors participate in architecture review, end-to-end testing, evidence capture, documentation maintenance, and final demonstration preparation. Each contributor must understand and be able to explain the work they submit.

## Parallel work and dependencies

Preparation can proceed in parallel when it does not require an unaccepted artifact:

- VM Engineer can prepare the separate Hybrid VM database foundation in parallel; this is not Stage 1 and does not change the application-only scope.
- Container Engineer can prepare Docker tooling and draft configuration while waiting for the application handoff.
- Amr can prepare Minikube and generic Kubernetes templates while waiting for the tested image.
- Sama can work on assigned Kubernetes manifests, validation scripts/commands, and evidence templates in coordination with Amr.
- Integration & Measurement Lead can prepare the test matrix and measurement sheet before Hybrid integration.

Final integration must wait for the required handoffs:
- Application Developer → VM Engineer: runnable application revision, dependencies, schema/seed/content initialization, environment contract, start command, health endpoint, and local test evidence.
- Application Developer → Container Engineer: same application package and runtime contract.
- Container Engineer → Amr: tested image tag/digest, image-loading method, exposed port, environment contract, health check, and build/run evidence.
- Amr + Sama → Integration Lead: reviewed Kubernetes manifests, cluster context, namespace, workload/service names, image tag, in-cluster PostgreSQL endpoint, replica/self-healing/scaling evidence, and known issues.
- VM Engineer → Integration Lead: VM reachable IP, PostgreSQL listener and access policy, routing/firewall requirements, database name/user contract, and connectivity evidence. Share credentials only through an approved secure channel.
- Integration Lead → Team Lead and workstream owners: Hybrid test results, proposal-defined measurements, comparison, limitations, and remaining actions.

## Handoff acceptance

Every handoff must record sender, receiver, files/paths, commit SHA or image tag/digest, configuration contract, exact commands, tests and actual results, evidence paths, known issues, and receiver decision in docs/handoff_log.md. A branch name is not an immutable revision. Never commit credentials.
