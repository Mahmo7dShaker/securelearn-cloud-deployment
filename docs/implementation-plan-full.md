# SecureLearn — Detailed Implementation Plan

**Project:** One Service, Four Ways
**Team size:** 7 contributors
**Core workstreams:** Team Lead, Application Developer, VM Engineer, Container Engineer, Kubernetes Engineer, Integration & Measurement Lead
**Kubernetes support:** one supporting contributor working with the Kubernetes primary owner
**Technology baseline:** Python Flask, PostgreSQL, Docker, Minikube, kubectl, Git, and GitHub. Ubuntu Server/VirtualBox are used only for the separate Hybrid VM database foundation prerequisite.

---

## 1. Purpose of This Plan

This document defines the practical execution plan for SecureLearn, from preparing the minimum working application through the four deployment models, measurement, documentation, and final demonstration. It reflects the latest project proposal and the current recorded implementation.

The project is deployment-focused. The same application and required data service are intended to be deployed as a Virtual Machine deployment, a container deployment, a Kubernetes deployment, and a Hybrid deployment. Deployment, operation, measurement, and explanation are the main objectives; additional application features are not a project priority.

## 2. Project Scope and Completion Target

### 2.1 Application

SecureLearn is a cybersecurity-awareness learning and assessment service. It adopts selected educational elements from the reference concept “Cybersecurity Awareness & Threat Intelligence Dashboard”, but remains deliberately limited to a two-component web application and data store.

The current application allows a user to:
- Browse awareness topics and learning modules.
- Select a quiz topic and answer multiple-choice and short scenario-based questions.
- Answer questions about phishing and basic cybersecurity safe practices.
- Receive a server-calculated score out of 100.
- Review correct/incorrect answers, the correct answer, and a short educational explanation.
- View a result summary and retrieve saved attempts.

The current content inventory is 15 Academy modules, 32 active questions, 10 quiz categories, 14 scenario-style questions, and 18 direct knowledge MCQs. The importer and current test evidence are the source of truth for these counts.

### 2.2 The two system components

**Component A — Flask Web Application**
- Serves the landing page, Academy, quiz topic selection, quiz submission, feedback, and results.
- Retrieves categorized quiz questions from PostgreSQL.
- Receives and validates submitted answers.
- Calculates a score out of 100 and prepares correct/incorrect feedback.
- Saves quiz attempts and retrieves stored results.

**Component B — PostgreSQL Database**
- Stores awareness topic/category labels.
- Stores quiz questions, answer options, correct-answer references, and explanations.
- Stores quiz attempts and immutable answer snapshots.
- Provides persistent storage independent of the application process.

### 2.3 Explicit scope limits

SecureLearn adopts the reference concept's cybersecurity-awareness content organization, quiz/assessment approach, educational feedback, and basic results presentation. The words “Threat Intelligence” identify the reference concept; they do not mean that threat-intelligence operations are included.

Do not add user authentication, personal user profiles, advanced analytics or charting, recommendation engines, live threat-intelligence feeds, IOC collection/lookup, threat-actor tracking, SIEM/SOC monitoring, alert correlation, vulnerability prioritization, MITRE ATT&CK mapping, external scanning, penetration testing, or unrelated cybersecurity tools. Use synthetic quiz content and test records only.

## 3. Seven Contributors and Six Core Workstreams

The current proposal lists seven contributors and six core workstreams. The Kubernetes workstream has one primary owner and one supporting contributor. Named ownership below follows the latest explicit team assignment; unconfirmed role owners remain role-based until the team confirms them.

### 3.1 Team Lead — Mahmoud Wajih
- Maintain project scope, schedule, task ownership, and progress checkpoints.
- Coordinate dependencies between workstreams.
- Maintain repository contribution visibility and the handoff log.
- Coordinate project reviews and required stakeholder communication.
- Ensure material decisions and acceptance outcomes are recorded.

### 3.2 Application Developer — owner to be confirmed
- Own the Flask application, awareness content, question categories, quiz workflow, scoring, feedback, and result review.
- Maintain PostgreSQL schema/seed data and the content importer.
- Define runtime configuration through environment variables.
- Test application/database communication and record local verification.

### 3.3 VM Engineer — owner to be confirmed
- Prepare Ubuntu Server in VirtualBox.
- Configure networking and record actual VM IP/resource allocation.
- Install/configure PostgreSQL for the separate Hybrid VM database foundation; this is not Stage 1 application work.
- Restrict PostgreSQL network access to the intended Hybrid source path and record the connection contract.
- Document repeatable PostgreSQL foundation setup and verification steps.

### 3.4 Container Engineer — owner to be confirmed
- Review application dependencies, start command, and environment contract.
- Prepare and maintain the Flask Dockerfile and Compose configuration.
- Run Flask and PostgreSQL as separate containers on a dedicated network.
- Configure persistent PostgreSQL storage.
- Verify data survives container restart/recreation and provide the tested application image handoff.

### 3.5 Kubernetes Engineer — Amr Ayman (Primary Owner)
Amr is accountable for Stage 3 end-to-end:
- Prepare Minikube and kubectl.
- Own the Kubernetes architecture and shared manifests.
- Deploy Flask as a Deployment with two replicas behind a Kubernetes Service.
- Deploy PostgreSQL as a separate in-cluster workload with an internal Service.
- Configure application-to-database connectivity and runtime configuration.
- Demonstrate Pod self-healing and scaling from two to four application replicas with one command.
- Review and integrate assigned work from Sama.
- Own final troubleshooting, evidence completeness, and Stage 4 handoff.

### 3.6 Kubernetes Assistant — Sama Seraj (Supporting Contributor)
Sama works directly with Amr; she is not a second independent owner of Stage 3:
- Prepare assigned YAML manifests/configuration and submit them for Amr's review.
- Help validate Minikube, namespaces, Deployments, Services, and Pod readiness.
- Run assigned internal connectivity, self-healing, and scaling tests.
- Capture logs, command outputs, screenshots, and evidence.
- Help debug reproducible failures and update assigned runbook sections.
- Amr reviews and integrates all changes into the accepted Stage 3 baseline.

### 3.7 Integration & Measurement Lead — owner to be confirmed
- Prepare the cross-stage test matrix and measurement methodology.
- Verify Minikube-to-VM reachability before Hybrid integration.
- Integrate the Kubernetes-hosted Flask application with PostgreSQL on the Hybrid VM database foundation after required handoffs are accepted.
- Verify stored quiz data remains available after application Pod deletion/recreation.
- Record proposal-defined measurements and the evidence-based deployment comparison.

### 3.8 Shared responsibilities

All seven contributors participate in architecture review, end-to-end testing, evidence capture, documentation maintenance, and review of the final system. Each contributor must understand the work they hand off.

## 4. Parallel Work and Handoff Rules

Preparation tasks may proceed in parallel when they do not depend on an unaccepted artifact. Final integration must wait for the relevant handoff.

**General handoff rule:** the sender identifies the deliverable, immutable commit/tag/version where available, configuration contract, run/test instructions, evidence, and known issues. The receiver verifies the package and records Accepted, Rejected, Accepted with issues, or Pending in docs/handoff_log.md.

**Dependency sequence:**
- Application Developer → VM Engineer: runnable source, dependencies, schema/seed/content initialization, environment contract, start command, health endpoint, and local test evidence.
- Application Developer → Container Engineer: same application package plus confirmed port, startup command, and dependency list.
- Container Engineer → Amr: tested image tag/digest, image-loading method, port, environment contract, health endpoint, and container evidence.
- Amr, supported by Sama → Integration & Measurement Lead: reviewed Kubernetes manifests, cluster context, namespace, resource names, image tag, in-cluster PostgreSQL endpoint, replica/self-healing/scaling evidence, and known issues.
- VM Engineer → Integration & Measurement Lead: verified VM address/network mode, PostgreSQL listener and access policy, database/user contract, connectivity method, and evidence. Share credentials securely.
- Integration & Measurement Lead → Team Lead and workstream owners: Hybrid test results, proposal-defined measurements, comparison, limitations, and remaining actions.

A branch name is not a substitute for a commit SHA. An uncommitted working tree cannot be handed off as an immutable revision.

## 5. Deployment Roadmap

### Stage 1 - Application (application-only)
Implement and verify Flask/PostgreSQL application behavior, 15 Academy modules, 32 quiz questions, schema/seed/importer, submission security, result snapshots, unit/integrity tests and application handoff. Stage 1 excludes Ubuntu, VM provisioning, Nginx deployment, Docker, Kubernetes and Hybrid.

### Stage 2 - Docker
Build a Docker image for Flask. Run Flask and PostgreSQL as two containers on the same Docker network. Use a volume to preserve database data across container restarts. See `docs/stages/stage-2-docker.md`.

### Stage 3 - Kubernetes
Use Minikube. Run Flask as a Deployment with two replicas and expose it through a Kubernetes Service. PostgreSQL must be a separate in-cluster workload with an internal Service. Demonstrate Pod self-healing and scale Flask from two to four replicas with one command. Amr is primary owner; Sama supports assigned implementation and tests. See `docs/stages/stage-3-kubernetes.md`.

### Hybrid VM database foundation prerequisite
Prepare and verify the Ubuntu/PostgreSQL VM that Stage 4 needs. This infrastructure workstream is separate from Stage 1 application delivery and is documented in `docs/stages/vm-foundation.md` and `docs/vm-foundation-plan.md`.

### Stage 4 - Hybrid
Run the containerized Flask application as a Deployment on the Stage 3 Kubernetes cluster and connect it to PostgreSQL on the separately prepared Hybrid VM database foundation using the VM's reachable IP address. Verify stored quiz data remains available after application Pods are deleted. Stage 4 does not use the Stage 3 in-cluster PostgreSQL workload. See `docs/stages/stage-4-hybrid.md`.

## 6. Testing and Acceptance

Use the agreed application-only Stage 1 scope and the proposal's deployment descriptions for Stages 2-4 acceptance criteria. Each criterion must have a reproducible verification procedure and retained evidence. Separate developer-local tests from deployment acceptance.

A deployment stage is Accepted only when:
- Its target topology is implemented in the named environment.
- Every mandatory acceptance criterion passes.
- Evidence is saved under the matching evidence/stage-* directory.
- Known limitations are documented.
- The receiver/reviewer records an explicit acceptance decision.

See docs/requirements-traceability-matrix.md and docs/testing.md.

## 7. Evaluation and Measurement

The latest proposal defines these comparison dimensions:
- Service start-up time.
- Disk space used.
- Idle memory consumption.
- Behaviour when the application is stopped.
- Effort required to run four copies of the application.

Record actual observations rather than assumed results. For each measurement, record environment, date/operator, hardware/software versions, application revision, exact commands/actions, repetitions, raw values, units, and evidence. Do not silently replace the proposal's metrics with unrelated benchmarks. See docs/measurements.md.

## 8. Documentation and Repository Handoff

Maintain the existing repository structure. Use:
- docs/index.md as the documentation entry point.
- docs/requirements-traceability-matrix.md for requirement-to-evidence traceability.
- docs/architecture.md for current and target architecture diagrams.
- docs/adr/ for material technical decisions.
- docs/team-roles-and-handoffs.md and docs/handoff_log.md for team coordination.
- docs/testing.md and docs/measurements.md for verification and comparison.
- docs/stages/ for stage status and acceptance.
- evidence/stage-*/ for actual stage evidence.

Do not create duplicate documentation or empty placeholder files. Keep credentials outside Git.

## 9. Project Integrity and Security

- Keep the application within the approved scope.
- Use synthetic test records.
- Do not commit .env files, passwords, tokens, private keys, or real secrets.
- Record source attribution and permission provenance accurately.
- Do not claim security certification or independent penetration testing without evidence.
- Contributors must understand, review, and be able to explain the work they submit.

## 10. Current Status and Open Work

- Stage 1 Application: implemented and locally tested; receiver acceptance pending; see TEST_RESULTS.md.
- Hybrid VM database foundation: Planned prerequisite; PostgreSQL/network acceptance not evidenced.
- Stage 2 Docker: Planned; current files are placeholders.
- Stage 3 Kubernetes: Planned; current manifests are placeholders.
- Stage 4 Hybrid: Planned; current files are placeholders.
- Deployment measurements: Not measured.
- Full manual accessibility acceptance and independent penetration testing: open.

Update this plan when implementation, decisions, dependencies, or stage status change. Never change a status without corresponding evidence.
