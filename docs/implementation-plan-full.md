# CET 322 – Introduction to Cloud Computing
## SecureLearn – Detailed Implementation Plan
- **Project:** One Service, Four Ways
- **Track:** D – Cybersecurity
- **Academic Year:** 2026/2027
- **Team Size:** 6 students

**Technology baseline:** Python Flask, PostgreSQL, Ubuntu Server, VirtualBox, Nginx, Docker, Minikube, kubectl, Git and GitHub

---

## 1. Purpose of This Plan

This document defines the practical execution plan for SecureLearn, from preparing the minimum working application through the four required deployment models, measurement, documentation and final demonstration. The plan follows the CET 322 course-project requirements and the scope established in the project proposal.

The project is deployment-focused. The same small service must be deployed as a Virtual Machine deployment, a container deployment, a Kubernetes deployment and a Hybrid deployment. The quality of deployment, operation, measurement and explanation is the main objective; additional application features are not a project priority.

## 2. Project Scope and Completion Target

### 2.1 Minimum service to implement

SecureLearn is a small web-based cybersecurity-awareness learning and assessment service. It adopts selected educational elements from the reference concept **“Cybersecurity Awareness & Threat Intelligence Dashboard”**, but remains deliberately limited to the course project's two-component web application and data store.

A user can:
- Browse awareness topics and open a quiz containing multiple-choice and short scenario-based questions.
- Answer questions about phishing and basic cybersecurity safe practices.
- Receive an automatically calculated score out of 100.
- Review correct/incorrect answers, the correct answer and a short educational explanation.
- View a simple results summary showing the score and correct/incorrect counts.
- Have quiz attempts stored in PostgreSQL and retrieve stored results through a simple results view.

Suggested introductory awareness categories are Phishing, Password Security, Multi-Factor Authentication (MFA), Social Engineering, Safe Browsing, Malware/Ransomware Awareness, Data Privacy and AI-related Scams. Use only the categories for which the team prepares suitable basic questions.

### 2.2 The two system components

**Component A – Flask Web Application**
- Serves the awareness landing/topic view, quiz interface, submission/feedback and simple results view.
- Retrieves categorized quiz questions from PostgreSQL.
- Receives and validates submitted answers.
- Calculates a score out of 100 and prepares correct/incorrect feedback.
- Shows the correct answers and short educational explanations.
- Saves quiz attempts and retrieves stored results.

**Component B – PostgreSQL Database**
- Stores awareness topic/category labels.
- Stores quiz questions, answer options, correct-answer references and short explanations.
- Stores quiz attempts, score, submission time and the minimum answer details needed for review.
- Provides persistent storage independent of the application process.

### 2.3 Explicit scope limits

The reference concept is used selectively. SecureLearn adopts its cybersecurity-awareness content organization, quiz/assessment approach, educational feedback and basic results presentation. The words “Threat Intelligence” identify the reference concept; they do not mean that threat-intelligence operations are included in this project.

Do not add user authentication, personal user profiles, advanced analytics or charting, recommendation engines, live threat-intelligence feeds, IOC collection/lookup, threat-actor tracking, SIEM/SOC monitoring, alert correlation, vulnerability prioritization, MITRE ATT&CK mapping, external scanning, penetration testing, or unrelated cybersecurity tools. Use synthetic quiz content and test records only. The application should remain small enough that deployment stages can be completed and demonstrated reliably.

## 3. Six-Specialty Work Structure

The implementation is organized around the six course specialities. These are workstreams, not assignments of named students.

### 3.1 Team Lead
- Keep the agreed reference-concept adaptation within scope: awareness content, quiz/assessment, educational feedback and basic results only; reject scope expansion into operational threat intelligence or SOC tooling.
- Maintain the overall schedule, task board and weekly progress review.
- Coordinate dependencies between the six workstreams and keep the project within the agreed scope.
- Maintain the shared GitHub repository structure and contribution visibility, including `docs/handoff_log.md` for explicit sender/receiver acceptance.
- Arrange weekly meetings and communicate with the teaching assistant.
- Track checkpoint readiness, unresolved blockers and submission status.

### 3.2 Application Developer
- Own the reference-concept adaptation inside the application: awareness topic/category structure, quiz and short scenario content, automatic assessment, educational feedback and the basic results summary.
- Keep the content introductory and awareness-oriented; do not implement threat-intelligence feeds, IOC analysis or SOC functions.
- Define the Flask application structure and routes for awareness topics, quiz, submission, feedback and simple results.
- Implement category-based question display and multiple-choice/short scenario-based quiz questions.
- Implement answer submission, automatic scoring out of 100, correct/incorrect marking and short educational explanations.
- Implement a simple results summary (score, correct count and incorrect count) and retrieval of stored attempts; avoid advanced analytics and charts.
- Implement PostgreSQL connection and data-access logic.
- Prepare the database schema and synthetic seed questions under the agreed awareness categories.
- Provide a health-check route and configuration through environment variables.
- Test application/database communication and verify that quiz attempts are stored and retrieved.

### 3.3 VM Engineer
- Prepare the Ubuntu Server virtual machine in VirtualBox.
- Configure networking and record the VM IP address and access method.
- Install the required runtime, PostgreSQL and Nginx for Stage 1.
- Configure Nginx as the reverse proxy to the Flask service.
- Ensure the SecureLearn awareness topics, quiz, feedback and results views open from the host browser.
- Document repeatable installation and startup steps.
- Preserve the Stage 1 VM as the database host for Stage 4 and verify remote database connectivity from the Kubernetes environment.

### 3.4 Container Engineer
- Review the application structure, dependencies, start command and environment-variable configuration for portability.
- Write and maintain the Flask application Dockerfile.
- Build and tag the application image.
- Prepare the Docker network for application-to-database communication.
- Run Flask and PostgreSQL as two separate containers on the same network.
- Configure a named volume for PostgreSQL data persistence.
- Provide reproducible build, run, stop, inspect and cleanup commands or Docker Compose configuration.
- Verify that database data survives container restart.

### 3.5 Kubernetes Engineer
- Review application port, health-check route, start command and environment-variable configuration for later Kubernetes deployment.
- Prepare and start the local Minikube cluster and confirm kubectl connectivity.
- Create and maintain Kubernetes YAML manifests.
- Deploy the Flask application as a Deployment with exactly two replicas initially.
- Expose the application through a Kubernetes Service.
- Make the application communicate with the database component in the Stage 3 Kubernetes deployment.
- Demonstrate self-healing by deleting a selected application Pod and observing its replacement.
- Scale the application from two to four replicas with one command.
- Verify that the Service continues to route requests to available Pods.

### 3.6 Integration & Measurement Lead
- Validate the reference-derived user workflow end to end in each deployment: select an awareness category, answer questions, receive a score and explanations, and retrieve the saved result.
- Check that the basic results summary remains functional after deployment changes.
- Plan and coordinate Stage 4 integration using the Stage 1 VM, Stage 2 application image and Stage 3 Kubernetes cluster.
- Ensure the Kubernetes-hosted Flask application connects to PostgreSQL on the Stage 1 VM using the VM's reachable IP address.
- Validate the complete awareness workflow through the hybrid deployment: categorized question retrieval, quiz submission, scoring, educational feedback and result persistence/retrieval.
- Coordinate a controlled measurement procedure across all four deployment models.
- Maintain the comparison table using actual team observations and evidence.
- Explain the placement of each component in the hybrid architecture and verify data persistence after application Pod deletion.

### 3.7 Shared work across all six specialities

The team jointly reviews the architecture, tests the complete service, captures screenshots and logs, maintains the README and report, prepares the architecture diagrams and backup video, rehearses the presentation, and ensures every member can explain the complete system. Documentation is a shared requirement; the course defines a separate documentation lead only for teams of seven or more.


## 3.8 Work-Now, Dependency and Handoff Rules

The team must work through explicit handoffs. A member should start every task that does not depend on another member's output, and must not block parallel preparation while waiting for the application or an image. A downstream member starts the dependent implementation only after receiving the defined handoff package and checking that it is complete.

**General handoff rule:** the sender commits the deliverable to the shared repository, records its location and version/commit, provides the required configuration and run/test instructions, and notifies the receiver. The receiver checks the package against the acceptance points below and either accepts it or returns a specific issue list. A verbal “it is ready” is not a handoff.

**Dependency sequence:**

- Application Developer → VM Engineer: runnable application source, requirements, database schema and seed data, environment-variable contract, start command, health endpoint and local test evidence.
- Application Developer → Container Engineer: the same application package, plus confirmed application port, container start command and dependency list. The Container Engineer may prepare Docker tooling and a draft Dockerfile before this handoff, but must build and validate the final image against the received application.
- Container Engineer → Kubernetes Engineer: tested, tagged application image, exact image tag, image-loading method for Minikube, exposed port, required environment variables, health endpoint and successful container test evidence.
- VM Engineer → Integration & Measurement Lead (and Kubernetes Engineer when connectivity testing is needed): VM IP/network mode, PostgreSQL database name and user, listening address, allowed client/network range, port, connection test method and confirmation that the database is running. Share credentials securely; never commit real passwords.
- Kubernetes Engineer → Integration & Measurement Lead: working Minikube context, namespace/resources, application Deployment and Service manifests, image tag, service access method, replica/self-healing/scaling evidence and confirmation that the cluster is ready for Stage 4.
- Integration & Measurement Lead → Team Lead and all owners: connectivity test result, hybrid acceptance result, measured values with test conditions, comparison table and unresolved blockers.
- Team Lead coordinates each handoff, records acceptance/rejection and ensures evidence is committed.

**Definition of a complete handoff:** (1) deliverable exists in the repository or an agreed secure channel; (2) its version/commit is identified; (3) configuration and commands are documented; (4) the sender has run the stated test; (5) the receiver has reproduced or inspected the test; and (6) open issues are explicitly listed. Do not pass passwords, tokens or private keys through Git.

### What each member can do immediately

- **Application Developer:** start application structure, routes, UI, question/category seed content, schema, scoring and feedback logic, environment-variable handling, health endpoint and local tests. No VM, Docker or Kubernetes setup is required to begin.
- **VM Engineer:** install VirtualBox/Ubuntu, configure host-to-VM networking, record the VM IP, install updates/Python/PostgreSQL/Nginx, create the database/user and prepare the Nginx reverse-proxy configuration template. The final application deployment and application-specific Nginx upstream are completed after the Application Developer's handoff.
- **Container Engineer:** install/check Docker, verify Docker daemon and permissions, review Flask packaging, prepare the Docker network/volume design, draft Dockerfile and Compose configuration, and document build/run commands. Final image build and runtime validation require the application handoff.
- **Kubernetes Engineer:** install/check kubectl and Minikube, verify virtualization/resources, start a test cluster, practise Deployment/Service/ConfigMap/Secret YAML and Pod inspection, and decide/document how the image will be loaded into Minikube. Final application manifests and deployment require the tested image handoff.
- **Integration & Measurement Lead:** create the test matrix and measurement sheet, define repeatable request/quiz scenarios, prepare evidence naming, and test whether Minikube can reach the VM early. The final hybrid connection test requires the VM database details and working Kubernetes deployment.
- **Team Lead:** create the task board/repository structure, assign owners and due dates, define handoff checkpoints, review commits, track blockers and verify that each stage has an evidence folder. These tasks start immediately and continue throughout the project.

## 4. Technical Design and Deployment Sequence

### 4.1 Common application configuration

Use one application codebase and one database schema across the deployment models. The codebase must support the agreed SecureLearn awareness workflow: categorized questions, multiple-choice/scenario answers, automatic score out of 100, concise explanations and a simple stored-results summary. Deployment-specific settings must be supplied through environment variables rather than hard-coded addresses or credentials. At minimum, the application needs database host, port, database name, username and password settings. Keep real credentials out of Git; use an example environment file with placeholders.

The Flask application should expose a simple health endpoint that confirms the application process is responding. Database-dependent routes should be tested separately to confirm that database connectivity is working.

### 4.2 Stage 1 – Virtual Machine (Week 10)

**Target architecture:** Host browser → Ubuntu VM / Nginx → Flask application → PostgreSQL on the VM.

Execution:
1. Create an Ubuntu Server VM in VirtualBox.
2. Configure a network mode that allows the host browser to reach the VM; record the VM IP address.
3. Update the operating system and install the required Python runtime, virtual-environment support, PostgreSQL and Nginx.
4. Create the PostgreSQL database and application database user. Apply the project schema and insert synthetic quiz questions.
5. Configure Flask to connect to the local PostgreSQL service.
6. Run Flask as a service or managed process on a local application port.
7. Configure Nginx as a reverse proxy to Flask.
8. Open the service from the host browser using the VM address and verify topic/category display, quiz submission, score/feedback and stored-result retrieval.
9. Record the exact installation, configuration, startup and verification steps.

**Stage 1 acceptance evidence:**
- Ubuntu VM is running.
- SecureLearn opens in the host browser through Nginx.
- Quiz submission is evaluated and stored in PostgreSQL.
- Stored results can be retrieved.
- Another team member can reproduce the setup by following the documented steps.

### 4.3 Stage 2 – Containers (Week 10, in parallel with Stage 1)

**Target architecture:** Browser/host → Flask application container ↔ PostgreSQL container, connected through one Docker network; PostgreSQL data stored in a named volume.

Execution:
1. Prepare a Dockerfile for the Flask application.
2. Build the application image and assign a clear version tag.
3. Create a dedicated Docker network.
4. Start a PostgreSQL container with database configuration and a named persistent volume.
5. Start the Flask application container on the same Docker network, using the PostgreSQL container name as the database host.
6. Publish the application port to the host and open SecureLearn in a browser.
7. Submit a quiz and verify automatic scoring, correct/incorrect explanations and the simple results summary; confirm the attempt is stored in PostgreSQL.
8. Restart the database container and confirm that the stored data remains available.
9. Record image build and container startup commands. Docker Compose may be used but is optional.

**Stage 2 acceptance evidence:**
- A working Flask application image exists.
- Flask and PostgreSQL run as two separate containers.
- Both containers are attached to the same Docker network and communicate successfully.
- PostgreSQL uses a volume.
- Data survives a container restart.
- The exact build and run procedure is documented.

### 4.4 Stage 3 – Kubernetes (Week 11)

**Target architecture:** Browser/host → Kubernetes Service → Flask Deployment (2 replicas initially); the Flask Pods communicate with a separate PostgreSQL workload exposed internally in the cluster.

The course explicitly requires the application Deployment with two replicas and a Service, self-healing and scaling. The proposed in-cluster PostgreSQL workload keeps the two application components available for this deployment model.

Execution:
1. Confirm that the machine has sufficient resources and that Minikube and kubectl are installed.
2. Start Minikube and verify cluster status.
3. Make the Flask image available to Minikube, using a documented image-loading or build method.
4. Prepare Kubernetes manifests for PostgreSQL configuration, persistent storage where supported by the local cluster, the PostgreSQL workload and its internal Service.
5. Prepare the Flask Deployment with two replicas and environment-based database connection settings.
6. Prepare a Kubernetes Service to expose the Flask application.
7. Apply the YAML manifests and verify that the Pods become Ready.
8. Open the application through the Service and test category-based question retrieval, quiz submission, scoring/feedback and stored-result retrieval.
9. Record the initial two-replica state.
10. Delete one application Pod and observe that the Deployment controller creates a replacement. Verify that the service remains available through the Service.
11. Scale the application from two to four replicas with one command and verify that four replicas become Ready.
12. Store all required YAML files and the exact deployment, inspection and scaling commands in the repository.

**Stage 3 acceptance evidence:**
- Minikube cluster is running.
- Flask Deployment has two Ready replicas initially.
- The application is exposed through a Kubernetes Service.
- Application and database components communicate.
- A deleted application Pod is replaced automatically.
- Scaling from two to four replicas is demonstrated with one command.
- Kubernetes YAML files are committed to the repository.

### 4.5 Stage 4 – Hybrid Deployment (Week 12)

**Required hybrid placement:**
- **Virtual Machine:** PostgreSQL runs on the Ubuntu VM prepared in Stage 1.
- **Containers:** The Flask application uses the image built in Stage 2.
- **Kubernetes:** The Flask application runs as a Deployment on the Stage 3 Minikube cluster.
- **Connection:** Flask connects to PostgreSQL using the reachable IP address of the Ubuntu VM.

Execution:
1. Keep the Stage 1 Ubuntu VM and PostgreSQL database running.
2. Confirm the VM IP address is reachable from the Kubernetes environment.
3. Configure PostgreSQL to accept connections from the intended team-controlled network interface and permit the application connection. Restrict access to the team environment; do not expose the database publicly.
4. Configure database access rules and firewall rules narrowly for the required connection.
5. Update the Flask Deployment configuration to use the VM IP address and the Stage 1 database credentials through environment variables or Kubernetes Secrets.
6. Deploy the Stage 2 Flask image to the Stage 3 Kubernetes cluster.
7. Verify that the Flask Pods become Ready and that the application can read categorized awareness questions and write quiz attempts to PostgreSQL on the VM.
8. Submit a quiz and confirm scoring, educational feedback and result storage/retrieval through the VM-hosted database.
9. Delete the application Pods and allow Kubernetes to recreate them.
10. Reopen the application and verify that the previously stored result is still present.
11. Draw the hybrid architecture and explain why the database and application are placed on their respective platforms.

**Stage 4 acceptance evidence:**
- Flask is running as a Kubernetes Deployment.
- PostgreSQL is running on the Stage 1 VM.
- The application connects to the VM database using its reachable IP address.
- Read and write operations succeed through the hybrid deployment.
- Data remains available after application Pods are deleted and recreated.
- The hybrid diagram and placement rationale are documented.

**Connectivity decision:** Confirm during Week 11 that the Minikube environment can reach the VM. If the normal network arrangement cannot support this, discuss the course-approved alternative with the teaching assistant before changing the architecture: run the Kubernetes cluster and its containers inside the VM. Do not assume this alternative without TA agreement.


### 4.6 Stage-by-Stage Ownership, Parallel Work and Handoffs

This section is the operational task contract for the six members. It clarifies what can be done immediately, what is blocked by another member, what must be delivered, and who accepts it. The stage requirements above remain the technical acceptance criteria.

#### Stage 1 – VM: who does what

**Application Developer**
- **Can start now:** implement the complete minimum SecureLearn workflow, database schema, seed questions, `.env.example`, requirements file, start command, health endpoint and local tests.
- **Must receive:** no infrastructure handoff is required to begin. For deployment debugging, request the VM's Python/runtime details and PostgreSQL connection parameters from the VM Engineer.
- **Must hand over:** application source committed to Git; exact commit; dependency file; schema/migration or SQL setup file; seed data; required environment variables; application port and start command; health endpoint; local run/test steps; evidence that quiz submission and results persistence work locally.
- **Handoff receiver:** VM Engineer and, in parallel, Container Engineer.

**VM Engineer**
- **Can start now, in parallel:** create Ubuntu Server VM; configure VirtualBox networking; record a stable/reproducible VM address; install updates, Python runtime, PostgreSQL and Nginx; create database and least-privilege application user; prepare Nginx configuration template; document OS and network setup.
- **Must receive before final deployment:** Application Developer's accepted source-code handoff, including dependencies, schema, environment-variable contract, port and start command.
- **Must hand over:** VM access/network notes; VM IP and network mode; PostgreSQL service status, database/user details and listening port; schema deployment result; Nginx configuration; application service/startup configuration; host-browser URL; repeatable installation and recovery steps; successful end-to-end test evidence.
- **Handoff receiver:** Integration & Measurement Lead for VM/network/database facts; Team Lead for Stage 1 evidence. The VM and database details are also needed for Stage 4.

**Container Engineer**
- **Can start now:** prepare Docker environment and draft container configuration in parallel; do not wait for VM completion.
- **Must receive for final Stage 2 work:** accepted application package from Application Developer. Stage 1 VM deployment is not a prerequisite for Stage 2.
- **Must hand over for Stage 2:** final Dockerfile, tagged image, network and volume configuration, exact build/run commands, successful app-to-PostgreSQL container test, persistence test and evidence. (The formal image handoff to Kubernetes occurs in Stage 2/3 transition.)

**Kubernetes Engineer**
- **Can start now:** install and validate Minikube/kubectl, check host resources/virtualization, start a basic cluster, practise YAML and verify image-loading options.
- **Must receive now:** no application artifact is required for environment preparation. The final Stage 3 deployment waits for the tested image from Container Engineer.
- **Must hand over at Stage 1:** a short readiness note confirming Minikube starts, kubectl works, available resources, chosen image-loading approach and any hardware/network blocker. This allows the team to address risks early.

**Integration & Measurement Lead**
- **Can start now:** define the same functional test cases for all deployment models; prepare a measurement/evidence template; check VM reachability from Minikube as soon as both environments are available.
- **Must receive:** VM IP/network details from VM Engineer and Minikube readiness/access details from Kubernetes Engineer for the early connectivity test.
- **Must hand over:** Stage 1 test results and early Minikube-to-VM connectivity verdict, including exact source/destination, command used and observed result. A failed test must include the suspected network layer and next diagnostic action, not just “connection failed.”

**Team Lead**
- **Can start now:** create repository folders/issues, assign owners, set handoff dates, and monitor the parallel Stage 1/Stage 2 work.
- **Must receive:** progress and blocker updates from all members; Stage 1 handoff packages from Application Developer and VM Engineer.
- **Must hand over:** recorded Stage 1 checkpoint status, accepted/rejected handoffs, owner and deadline for every blocker, and confirmation that installation steps and evidence are committed.

**Stage 1 exit gate:** host browser reaches SecureLearn through Nginx on Ubuntu; Flask communicates with PostgreSQL; a quiz attempt is stored and retrieved; installation is reproducible. The Application Developer's code handoff and VM Engineer's deployment handoff must both be accepted.

#### Stage 2 – Containers: who does what (runs in parallel with Stage 1)

**Application Developer**
- Continues fixing and stabilizing the same application code; provides the agreed container port, start command and environment-variable contract.
- Responds to reproducible application defects raised by Container Engineer. Do not create a separate container-only codebase.

**Container Engineer**
- **Can start before application handoff:** install/check Docker, validate daemon access, prepare a network and named-volume design, draft Dockerfile/Compose file and test a minimal throwaway container if useful.
- **Must receive:** Application Developer's accepted application handoff.
- **Then does:** build and tag the actual Flask image; run it with PostgreSQL as a separate container on the same Docker network; configure persistent PostgreSQL volume; publish the application port; run the complete awareness/quiz/results workflow; restart PostgreSQL and verify persistence.
- **Must hand over:** committed Dockerfile and Compose file or exact commands; image name and immutable/versioned tag; build context and build command; exposed port; environment-variable list; network/volume names; successful logs/test evidence; persistence test result; cleanup instructions; any known limitations.
- **Handoff receiver:** Kubernetes Engineer for image and runtime contract; Team Lead for Stage 2 evidence.

**VM Engineer**
- Continues completing and documenting Stage 1. The Docker image is not required for the VM deployment. Share the VM's network details with Integration Lead for early Stage 4 connectivity checks.

**Kubernetes Engineer**
- Continues Minikube/YAML preparation. May review the Docker image contract when available, but must not independently rebuild or modify the application image without coordinating with Container Engineer.

**Integration & Measurement Lead**
- Runs the same functional test cases against VM and container deployments; records test conditions and any differences. Do not compare performance until the request path and test conditions are consistent.

**Team Lead**
- Ensures Stage 1 and Stage 2 proceed concurrently during Week 10, tracks the Application Developer handoff as a shared dependency, and checks that neither infrastructure owner waits unnecessarily for the other.

**Stage 2 exit gate:** Flask and PostgreSQL run as separate containers on one Docker network; the application works; PostgreSQL data persists through container restart; image, commands and evidence are committed. The exact image tag and configuration contract are accepted by Kubernetes Engineer.

#### Stage 3 – Kubernetes: who does what

**Kubernetes Engineer**
- **Can start before image handoff:** complete Minikube setup, test cluster health, prepare generic Deployment/Service/ConfigMap/Secret YAML templates, decide service exposure method, and practise scaling and Pod deletion.
- **Must receive:** Container Engineer's tested image handoff (image tag, port, startup contract, environment variables and health endpoint).
- **Then does:** load/use the exact image in Minikube; prepare final manifests; deploy Flask with two replicas and a Service; deploy/configure the PostgreSQL component for the Stage 3 deployment; verify full application workflow; demonstrate Pod self-healing; scale from two to four replicas with one command.
- **Must hand over:** committed YAML; image tag and loading instructions; namespace/resource names; Service access instructions; commands for apply/inspect/delete/scale; two- and four-replica evidence; self-healing evidence; database connectivity test; known limitations.
- **Handoff receiver:** Integration & Measurement Lead for Stage 4 integration and Team Lead for Stage 3 checkpoint.

**Container Engineer**
- Supports image-loading/debugging issues and confirms the Kubernetes image is the same tested Stage 2 artifact. Does not silently change the image tag or Dockerfile after handoff; any new image must be versioned and re-handed over.

**VM Engineer**
- Keeps the Stage 1 VM/database available and supplies verified IP/network/listening details. Helps diagnose PostgreSQL bind/firewall/access-rule issues for Stage 4, but does not change network exposure without coordination.

**Integration & Measurement Lead**
- **Can start now:** use the VM and Minikube readiness information to run early connectivity tests during Week 11.
- **Must receive:** VM database/network handoff from VM Engineer and Minikube readiness from Kubernetes Engineer.
- **Must hand over:** a documented Minikube-to-VM reachability verdict before Stage 4 begins; if it fails, a diagnostic report and proposed course-approved alternative for Team Lead/TA discussion.

**Application Developer**
- Fixes application-level defects and confirms DB configuration can be supplied externally. No new feature development is expected; Stage 3 should use the same code and behavior.

**Team Lead**
- Verifies the Week 11 checkpoint: two Ready replicas, Service, self-healing and scaling evidence. Escalates hardware problems immediately because Stage 4 depends on Kubernetes.

**Stage 3 exit gate:** two Flask replicas are Ready behind a Service; deleting a Pod causes replacement; scaling to four works with one command; application and database components communicate; YAML and evidence are committed. The cluster is ready for hybrid configuration.

#### Stage 4 – Hybrid: who does what

**Integration & Measurement Lead – integration owner**
- **Must receive:** accepted Stage 1 VM/database handoff, accepted Stage 2 image handoff and accepted Stage 3 Kubernetes handoff.
- **Then does:** coordinate the hybrid deployment; confirm VM reachability from the actual Kubernetes network; validate database listening/access/firewall settings with VM Engineer; configure the Kubernetes application to use the Stage 1 VM database; run read/write and end-to-end quiz tests; delete/recreate application Pods and verify stored results remain; run controlled measurements and complete the comparison.
- **Must hand over:** hybrid architecture diagram and placement rationale; tested connection path; evidence of successful read/write; persistence-after-Pod-deletion evidence; measurement method, raw observations, comparison table and limitations.
- **Handoff receiver:** Team Lead and all members for report/demo.

**VM Engineer**
- Keeps the original Stage 1 PostgreSQL instance as the hybrid database; verifies bind address, database access rules and host firewall; grants only the required network access; confirms the database is not exposed publicly; supplies connection details securely; supports diagnosis.
- **Must not:** create a new database for hybrid or silently move the database away from the Stage 1 VM.

**Container Engineer**
- Supplies the exact Stage 2 image and confirms its tag/digest and runtime contract. Helps troubleshoot image startup only; does not rebuild unless a defect requires a new version and a new handoff.

**Kubernetes Engineer**
- Applies the hybrid Deployment configuration using the exact Stage 2 image and VM database endpoint; preserves the required Deployment/Service behavior; verifies Pods become Ready and documents the final manifests. Coordinates changes with Integration Lead and VM Engineer.

**Application Developer**
- Supports DB connection/configuration defects and verifies the same application code supports the external VM database endpoint. No new application feature or separate hybrid code branch is expected.

**Team Lead**
- Confirms all three upstream stage handoffs are accepted before hybrid sign-off; coordinates the TA-approved alternative if normal Minikube-to-VM networking is not possible; ensures final evidence and actual measurements are included in the report.

**Stage 4 exit gate:** the Kubernetes-hosted Flask application uses the Stage 2 image and reads/writes to PostgreSQL on the Stage 1 VM through the VM's reachable IP; previously stored data remains after application Pods are deleted and recreated; diagram, rationale and measurements are complete.

### 4.7 Handoff Register (must be maintained in the repository)

Maintain a simple `docs/handoff_log.md` with one entry per transfer. Each entry must contain: stage, sender, receiver, deliverable, repository path, commit/tag, configuration supplied, tests run and result, evidence path, open issues, receiver decision (Accepted / Rejected / Accepted with issues), date and next owner. A rejected handoff must identify the exact missing item and return to the sender; it must not be treated as completed work.

## 5. Measurement and Comparison Procedure

The comparison is a core academic outcome. Measurements must come from the team's own tests; do not estimate or fabricate values.

### 5.1 Required comparison measures

Collect the following for VM, Containers, Kubernetes and Hybrid:

1. **Time to start the service:** elapsed time from the documented start/deploy action until the service is ready to accept requests.
2. **Disk space used:** record the storage footprint using a consistent method and state what is included (VM disk, image/container storage, Kubernetes image and manifests, or hybrid footprint).
3. **Memory used when idle:** record memory after the service is ready and idle for a consistent observation period. State whether the measurement includes the platform overhead.
4. **Behaviour when the application is stopped:** record whether the service becomes unavailable, restarts automatically, or remains available through other replicas. Describe the exact failure action used.
5. **Effort to run four copies of the application:** record the practical steps/commands and the effort required to run four application instances in each model.

### 5.2 Fair measurement rules

- Use the same application version and equivalent database contents for all four models.
- Use the same host machine wherever possible and record its relevant specifications.
- Use the same readiness test and a consistent start-time definition.
- Keep the idle observation period consistent.
- Record the measurement method, raw values, date and evidence for each result.
- Distinguish application resource use from platform overhead; do not compare unlike measurements without explaining the difference.
- Repeat measurements where practical and report the observed values and any variation.
- Record qualitative observations for stop/failure behaviour and four-copy effort; do not force them into unsupported numeric values.

### 5.3 Comparison table to complete with actual results

| Measure | VM | Containers | Kubernetes | Hybrid |
|---|---|---|---|---|
| Time to start the service | To measure | To measure | To measure | To measure |
| Disk space used | To measure | To measure | To measure | To measure |
| Memory used when idle | To measure | To measure | To measure | To measure |
| Behaviour when the application is stopped | To test | To test | To test | To test |
| Effort to run four copies of the application | To assess | To assess | To assess | To assess |

## 6. Repository and Documentation Plan

Add `docs/handoff_log.md` as a required coordination artifact. Record each formal handoff using the fields defined in Section 4.7; link the relevant commit/tag, test evidence and receiver decision. This log is separate from the technical README and makes dependencies and ownership auditable.


Use one shared Git repository. Keep the structure simple and make every stage reproducible. Suggested structure:

```text
SecureLearn/
├── app/
│   ├── application source files
│   ├── templates/
│   └── static/
├── database/
│   ├── schema.sql
│   └── seed.sql
├── vm/
│   └── installation-and-nginx-steps.md
├── docker/
│   ├── Dockerfile
│   └── compose.yaml              # optional
├── kubernetes/
│   ├── database/
│   ├── application-deployment.yaml
│   └── application-service.yaml
├── docs/
│   ├── architecture/
│   ├── measurements/
│   ├── screenshots/
│   ├── report/
│   └── backup-video-notes.md
├── .env.example
├── .gitignore
└── README.md
```

The README must explain prerequisites, how to configure the environment, how to run the application, how to deploy each model, how to verify the service, and how to clean up resources. Include commands that were actually tested. Do not commit real passwords, API keys or credentials. A `.env.example` should contain placeholders only.

Capture evidence as each stage is completed rather than trying to recreate screenshots at the end. Keep a short issue log recording the problem, cause, fix and verification.

## 7. Week-by-Week Execution Plan

The course schedule is Weeks 9–13, with final demonstrations in Weeks 13–14. The course workload target is approximately four hours per student per week outside scheduled lab time (about twenty hours total). Stages 1 and 2 are intended to proceed in parallel.

### Week 9 – Preparation and Proposal
- Confirm the Track D scope and the two components.
- Confirm the six-specialty work structure and project communication method.
- Create the shared GitHub repository and initial folder structure.
- Agree the application/database interface, schema and environment-variable names.
- Confirm the machine available for VirtualBox and Minikube; request a laboratory machine early if required.
- Submit the proposal by the end of Week 9 and obtain TA feedback.

**Exit condition:** Approved project direction, repository available, minimum service design agreed, and hardware feasibility checked.

### Week 10 – Application, VM and Containers
- Implement the minimum SecureLearn awareness workflow: topic categories, multiple-choice/scenario quiz questions, score out of 100, correct/incorrect explanations and simple results summary.
- Prepare PostgreSQL schema/seed data and validate application-to-database communication locally.
- Build Stage 1 Ubuntu VM deployment with Nginx and PostgreSQL.
- In parallel, build the Docker image and run Flask/PostgreSQL as two containers on one network with a persistent volume.
- Test topic/category display, quiz submission, score calculation, educational feedback and result retrieval in both deployments.
- Capture Stage 1 and Stage 2 screenshots, commands and measurements.
- Attend Checkpoint 1: the service opens from the host browser on the VM, and the two containers communicate with data surviving restart.

**Exit condition:** Stage 1 and Stage 2 acceptance evidence is complete.

### Week 11 – Kubernetes
- Start and validate Minikube.
- Deploy the application with two replicas and expose it through a Service.
- Deploy/configure the database component for the Kubernetes model and verify connectivity.
- Demonstrate Pod deletion and replacement.
- Scale from two to four replicas with one command.
- Commit YAML files and record all commands.
- Test VM-to-cluster network reachability for the upcoming hybrid stage.
- Attend Checkpoint 2: two replicas are Ready behind a Service and a deleted Pod is replaced.

**Exit condition:** Stage 3 acceptance evidence is complete and hybrid network feasibility is confirmed.

### Week 12 – Hybrid and Measurements
- Keep PostgreSQL on the Stage 1 VM.
- Connect the Kubernetes-hosted Flask application to the VM database using the VM IP address.
- Verify categorized awareness-question retrieval, quiz submissions, scoring/educational feedback and persisted results.
- Delete/recreate application Pods and verify that database records remain.
- Complete the architecture diagram and placement explanation.
- Run the four-model measurement procedure and fill the comparison table with actual results.
- Attend Checkpoint 3: the hybrid service is operating and can read/write the VM-hosted database.

**Exit condition:** Stage 4 works and the comparison has evidence-backed measurements.

### Week 13 – Finalization and Submission
- Freeze the application scope and avoid adding features.
- Review the repository from a clean setup perspective; verify all instructions and YAML files.
- Complete the README and technical report (maximum eight pages).
- Ensure the report contains the problem/users, architecture diagram, Stages 1–4 with steps and screenshots, comparison table and discussion, encountered problems and fixes, individual contributions, references and AI-use statement.
- Record the approximately three-minute backup video showing the service under all four deployment models.
- Prepare the ten-minute presentation and rehearse the five-minute Q&A.
- Complete the contribution statement and confidential peer evaluation for each member.
- Submit the repository, report, video and peer-evaluation material through the announced channel.

**Exit condition:** All Week 13 deliverables are complete, tested and ready for demonstration.

### Week 14 – Final Demonstration
- Attend the scheduled final demonstration if assigned in Week 14.
- Demonstrate the working hybrid system and be ready to answer questions about every stage.
- Ensure every team member can explain the complete system, not only their specialist workstream.

## 8. Checkpoints, Final Demo and Report

### 8.1 Laboratory checkpoints
- **Checkpoint 1 – Week 10:** VM service opens in host browser through Nginx; the two containers communicate; data survives container restart.
- **Checkpoint 2 – Week 11:** Two application replicas are Ready behind a Service; deleting a Pod results in a replacement.
- **Checkpoint 3 – Week 12:** Kubernetes application reads and writes the database on the VM; data remains after application Pods are deleted.

If a checkpoint is not passed, address the issue and clear it at the next session. A missed Kubernetes checkpoint is particularly urgent because Stage 4 depends on it.

### 8.2 Final demonstration – 10 minutes
1. **1 minute – Problem:** users, problem and service.
2. **2 minutes – Architecture:** one diagram showing the four models and the hybrid design.
3. **4 minutes – Live system:** hybrid deployment in operation, followed by scaling from two to four replicas.
4. **1 minute – Self-healing:** delete the Pod selected by the teaching assistant; show replacement and continued access to stored data.
5. **2 minutes – Results:** four-way comparison and the team's main conclusion.

Every member must present a segment or answer a question. Stages 1 and 2 should also be evidenced by the checkpoints and backup video.

### 8.3 Technical report – maximum eight pages
Follow the course structure:
1. Problem and users (approximately half a page).
2. System architecture with a diagram.
3. Stages 1–4: what was built, main steps and a screenshot for each stage.
4. Comparison table with the team's measurements and a short discussion.
5. Problems encountered and how they were resolved.
6. Individual contributions, references and statement on AI-tool use.

## 9. Risk Management and Fallbacks

| Risk | Prevention / response |
|---|---|
| Insufficient hardware for Minikube | Check hardware in Week 9 and request a laboratory machine before the Kubernetes week. |
| VM not reachable from host | Validate VirtualBox network mode and host-browser access during Stage 1. |
| Docker containers cannot communicate | Verify both containers are attached to the same user-defined network and use the database container name as host. |
| Database data is lost on restart | Verify the named volume is mounted at the PostgreSQL data directory and test restart persistence. |
| Minikube cannot access the application image | Use a documented image-loading/build method and verify the image is available to the cluster. |
| Pod does not become Ready | Inspect Pod events, logs, image availability, environment variables and database connectivity. |
| Hybrid cluster cannot reach VM database | Test connectivity in Week 11, then review VM network mode, PostgreSQL listen/bind configuration, access rules and firewall. Restrict access to the team network. |
| Work expands beyond the required service | Keep only awareness categories, short quiz/scenario questions, automatic scoring, concise explanations and simple result storage/retrieval; exclude live threat intelligence and advanced dashboard functions. |
| A checkpoint is missed | Record the blocker, agree a recovery action immediately and clear it at the next lab. |

If Kubernetes cannot run on available hardware, first request a laboratory machine. If the cluster still cannot be run, submit the Kubernetes YAML files and a short explanation of the intended design. Under the course rules, this fallback limits Stage 3 and Stage 4 to up to half of their marks. The alternative of running the cluster and containers inside the VM must be agreed with the teaching assistant.

## 10. Academic Integrity and Security Rules

- Use original team work. Acknowledge open-source software, official images and public tutorials in the report.
- AI assistants may be used for code/configuration help in accordance with university policy. Declare their use in the report, and ensure every member can explain the submitted work.
- Use only synthetic or openly published data. Do not use real personal, patient or student records.
- Run experiments only on machines owned and operated by the team. Do not scan or attack external networks.
- Do not commit real passwords, database credentials or keys to the repository.
- Restrict PostgreSQL network access to the required team-controlled environment.

## 11. Completion Checklist

- [ ] SecureLearn awareness categories and multiple-choice/scenario quiz work.
- [ ] Automatic score out of 100, correct/incorrect feedback and concise explanations work.
- [ ] Simple results summary and PostgreSQL attempt storage/retrieval work.
- [ ] Stage 1: Ubuntu VM, Nginx, host-browser access and repeatable setup steps.
- [ ] Stage 2: application image, two communicating containers, shared Docker network and persistent volume.
- [ ] Stage 3: Minikube, two-replica Deployment, Service, self-healing, scale 2→4 and committed YAML.
- [ ] Stage 4: Kubernetes application connects to PostgreSQL on the VM using the VM IP; data survives Pod deletion.
- [ ] Four-model measurements are collected and comparison table is complete.
- [ ] Architecture diagrams, screenshots, issue log and tested commands are saved.
- [ ] README enables another person to run the system.
- [ ] Technical report is no more than eight pages and includes all required sections.
- [ ] Backup video is approximately three minutes and shows all four models.
- [ ] Ten-minute presentation and five-minute Q&A are rehearsed.
- [ ] Contribution statement and confidential peer evaluations are complete.
- [ ] Every member can explain the complete architecture and deployment stages.

---

**Reference-concept note:** SecureLearn takes selected elements from “Cybersecurity Awareness & Threat Intelligence Dashboard”: cybersecurity-awareness topic organization, quiz/assessment, educational feedback and a simple results view. Threat-intelligence feeds, IOC analysis, SOC monitoring and other operational threat-intelligence functions are explicitly excluded.

**Planning note:** The course specification defines the required outcomes and checkpoints. Specific implementation details in this plan—such as Flask, PostgreSQL, the in-cluster database arrangement for Stage 3, repository folders, awareness categories and the measurement procedure—are the team's proposed execution choices for SecureLearn. Any material change to the required hybrid topology or the course-approved fallback should be discussed with the teaching assistant.
