# CET 322 – SecureLearn
## Stage 1 Execution Plan: Virtual Machine
- **Course:** CET 322 – Introduction to Cloud Computing
- **Project:** One Service, Four Ways
- **Track:** D – Cybersecurity
- **Stage:** 1 – Virtual Machine (Week 10)
- **Team structure:** Six specialities; no individual names assigned in this plan

**Application stack:** Python Flask + PostgreSQL + Ubuntu Server + VirtualBox + Nginx
**Application direction:** Cybersecurity awareness quiz and lightweight results dashboard, adopting selected educational and assessment elements from the reference concept “Cybersecurity Awareness & Threat Intelligence Dashboard”

---

## 1. Purpose and Stage 1 Target

This document is the execution guide for **Stage 1 only**. It defines the exact work, sequence, dependencies, handoff files, integration checks and acceptance evidence for the six project specialities.

The Stage 1 target is one working SecureLearn deployment on an Ubuntu Server virtual machine created in VirtualBox. The Flask application must be served through Nginx and accessible from the host computer's browser. PostgreSQL will run on the same VM for this stage. The installation and configuration steps must be documented so another person can reproduce the deployment.

The application will adopt only the relevant parts of the reference concept **“Cybersecurity Awareness & Threat Intelligence Dashboard”**: organized cybersecurity-awareness learning content, multiple-choice and short scenario-based quiz questions, automatic evaluation, concise explanations, and a simple results/statistics view. The words “Threat Intelligence” identify the reference concept; they do **not** mean that threat-intelligence ingestion, IOC analysis, SOC monitoring or threat-alert capabilities are part of SecureLearn.

**Official course requirements for Stage 1:**
1. Create an Ubuntu virtual machine using VirtualBox.
2. Install the service and serve it through Nginx so it opens in the host browser.
3. Run the data store on the same VM or on a second VM.
4. Document the installation steps so another person can repeat them.

For SecureLearn, this plan selects **one Ubuntu VM containing Nginx, Flask and PostgreSQL**. This is the simplest arrangement for Stage 1 and preserves the same VM as the database host required later by Stage 4.

### 1.1 What is adopted from the reference concept

The agreed adaptation is limited to:
- **Awareness-content organization:** questions are grouped under understandable cybersecurity-awareness topics.
- **Quiz design:** multiple-choice questions and short scenario-based questions.
- **Evaluation:** automatic scoring, correct/incorrect marking and short explanations that teach the safe practice.
- **Basic results presentation:** a simple result summary and stored-attempt retrieval.

The reference concept's threat-intelligence functions are explicitly out of scope. No live feeds, IOC lists/lookups, threat actor tracking, vulnerability prioritization, SIEM/SOC dashboard, MITRE ATT&CK mapping or alert correlation will be developed. Also excluded are authentication, user profiles, advanced analytics, charts and recommendation engines.

## 2. What Must Work at the End

A user opens the VM address in the host browser. Nginx receives the HTTP request and forwards it to the Flask application. Flask reads categorized awareness questions from PostgreSQL, accepts submitted answers, calculates the score, returns correct-answer explanations, and stores the result in PostgreSQL. The user can view a straightforward result summary showing the score and correct/incorrect answers; stored attempts can be retrieved through a simple results view.

**Stage 1 request/data flow:**

```text
Host Computer Browser
        |
        | HTTP request to VM IP
        v
Ubuntu Server VM (VirtualBox)
        |
        v
Nginx (port 80)
        |
        | reverse proxy to localhost
        v
Flask Application (127.0.0.1:5000)
        |
        | local database connection
        v
PostgreSQL (localhost:5432)
```

The browser must access the service through Nginx. Accessing Flask directly through port 5000 is not sufficient evidence that the Nginx requirement has been met.

## 3. Minimum Application Scope and Technical Contract

### 3.1 Required SecureLearn functions

The application must remain a small cybersecurity-awareness learning and assessment service. It adopts the relevant educational and assessment pattern from the reference concept, not its operational threat-intelligence capabilities.

It must:
- Organize awareness questions into clear topic categories.
- Display multiple-choice questions, including short real-life-style scenarios, focused on phishing and basic cybersecurity safe practices.
- Accept a user's selected answers.
- Calculate and display the score automatically, preferably as a score out of 100.
- Show which answers were correct or incorrect, the correct answer, and a short educational explanation.
- Display a simple result summary: total score, number of correct answers, number of incorrect answers, and the submitted attempt.
- Store quiz attempts/results and allow stored results to be retrieved in a simple results view.

The question bank may use these awareness topic labels where relevant to the agreed basic-awareness scope: **Phishing; Password Security; Multi-Factor Authentication (MFA); Social Engineering; Safe Browsing; Malware/Ransomware Awareness; Data Privacy; and AI-related Scams.** These are content categories, not separate advanced modules. Keep question content introductory and awareness-oriented.

Use synthetic quiz questions and test submissions only. Do not add user authentication, personalized user profiles, advanced analytics, charts, recommendation engines, threat-intelligence feeds, IOC investigation, SOC operations, vulnerability prioritization, MITRE ATT&CK integration, alert correlation, network scanning, or unrelated security tools.

### 3.2 Two components

**Component A – Flask application**
- Serves the awareness landing/quiz page, quiz submission, feedback and simple results views.
- Displays questions grouped by awareness topic/category.
- Validates submitted answers and calculates the score.
- Shows correct/incorrect answers and concise educational explanations.
- Reads questions and writes/reads quiz attempts through PostgreSQL.
- Reads database connection settings from environment variables.

**Component B – PostgreSQL data store**
- Stores awareness topic/category labels.
- Stores quiz questions, answer options, correct-answer information and explanations.
- Stores quiz attempts, submitted answers or the minimum data needed for result review, score and submission timestamp.
- Runs locally on the same Ubuntu VM in Stage 1.

**Suggested minimum data entities:** `categories`, `questions`, `question_options` (or equivalent answer fields), `quiz_attempts`, and `attempt_answers` (if needed to support answer review). The Application Developer may choose a simpler normalized schema, provided all required functions work.

### 3.3 Interface agreement before parallel work

The Application Developer and VM Engineer must agree on these values before integration. The values below are the proposed Stage 1 defaults; change them only if the team records one agreed alternative.

| Setting | Stage 1 agreed default |
|---|---|
| Application runtime | Python 3 with virtual environment |
| Flask bind address | `127.0.0.1` |
| Flask port | `5000` |
| Nginx public VM port | `80` |
| Database engine | PostgreSQL |
| Database host from Flask | `127.0.0.1` |
| PostgreSQL port | `5432` |
| Database name | `securelearn_db` |
| Database user | `securelearn_app` |
| Configuration | Environment variables; no credentials hard-coded |
| Public entry point | `http://<VM-IP>/` |

The Application Developer supplies a `.env.example` with placeholder values only. Real passwords must not be committed to GitHub.

## 4. Six-Speciality Work Allocation

The six roles are used as parallel workstreams. This is a task and dependency plan, not a named-member assignment.

### 4.1 Team Lead – coordination and integration control

**Can start immediately**
- Create the Stage 1 task board/checklist and shared communication channel.
- Confirm the Stage 1 scope and prevent unrequested application features.
- Create or verify the shared repository and agree the branch/commit process.
- Agree with the Application Developer and VM Engineer on the interface settings in Section 3.3.
- Set handoff deadlines and schedule short integration checks.
- Confirm that the team has a suitable computer and sufficient resources for VirtualBox.

**Needs from others**
- From Application Developer: application delivery checklist, run instructions, environment-variable names and database scripts.
- From VM Engineer: VM access method, VM IP, Nginx configuration and installation evidence.
- From Integration & Measurement Lead: test results and evidence checklist.

**Must hand over**
- Confirmed Stage 1 scope and interface contract.
- Stage 1 task/status checklist and integration schedule.
- Final Stage 1 completion review against the acceptance criteria.

**Must not do**
- Do not independently rewrite the application or redo the VM configuration. Coordinate and verify; the specialist workstreams produce those artefacts.

### 4.2 Application Developer – application and database readiness

**Can start immediately**
- Create the Flask application structure and a simple awareness landing/quiz/results interface.
- Implement category-based question display, multiple-choice and short scenario-based questions, answer submission, automatic scoring (score out of 100), correct/incorrect feedback and concise explanations.
- Implement a simple result summary (score, correct count, incorrect count) and stored-attempt retrieval; do not build advanced analytics or charts.
- Design the PostgreSQL schema for categories, questions/options, attempts and the minimum answer-review data; prepare `schema.sql`.
- Prepare synthetic quiz questions in `seed.sql`, organized under the agreed awareness categories.
- Implement database access using environment variables.
- Provide a health route, for example `/health`, to check that Flask responds.
- Test the application locally with PostgreSQL before handing it over.

**Must provide to the VM Engineer**
1. Application source code in the agreed repository path.
2. `requirements.txt` with all Python dependencies pinned or clearly specified.
3. `schema.sql` to create the required tables.
4. `seed.sql` containing synthetic quiz questions.
5. `.env.example` listing the required variable names and placeholder values.
6. A short run guide showing how to create the virtual environment, install dependencies and start Flask.
7. A successful local test showing quiz submission and result persistence.

**Must provide to the Container Engineer later**
- The same clean application source, requirements file and environment-variable contract. Stage 1 does not require building a Docker image.

**Must not do**
- Do not hard-code the VM IP, database password or deployment-specific database address in the application.
- Do not require the VM Engineer to invent the schema or application settings.

### 4.3 VM Engineer – Ubuntu, PostgreSQL service and Nginx deployment

**Can start immediately, without waiting for application code**
- Check host hardware capacity and install/verify VirtualBox.
- Create the Ubuntu Server VM.
- Choose and document a VirtualBox network mode that allows the host browser to reach the guest VM.
- Update Ubuntu and record the VM IP address.
- Install Python runtime/virtual-environment support, PostgreSQL and Nginx.
- Confirm PostgreSQL and Nginx services start correctly.
- Prepare the Nginx reverse-proxy configuration template, initially pointing to the agreed Flask address and port.

**Needs from Application Developer**
- Source code, `requirements.txt`, database scripts, environment-variable names and run instructions.
- Confirmation of the Flask bind address and port.

**After receiving the application handoff**
1. Create the PostgreSQL database and application user.
2. Apply `schema.sql` and `seed.sql`.
3. Place the application in the agreed VM directory and create its Python virtual environment.
4. Install Python dependencies.
5. Configure the application environment variables securely.
6. Start Flask on `127.0.0.1:5000` (or the agreed local address/port).
7. Configure Nginx to proxy host-browser requests to Flask.
8. Enable the required services/startup behaviour and verify after restart.
9. Test from the host browser using `http://<VM-IP>/`.

**Must hand over**
- Running Ubuntu VM and its documented access/network settings.
- VM IP address and the host-browser URL.
- Working Nginx reverse-proxy configuration.
- PostgreSQL database and application user ready for the Flask application.
- Repeatable installation and deployment guide, including exact commands and configuration locations.
- Screenshots or logs proving the service opens from the host browser.

**Important boundary**
The VM Engineer installs and operates the PostgreSQL server and applies the database scripts. The Application Developer owns the schema, seed data and application-side database logic. This prevents both roles from independently creating incompatible database structures.

### 4.4 Container Engineer – Stage 2 preparation only

Stage 1 does not require Docker deployment. The Container Engineer must not repeat the VM Engineer's installation work.

**Can start immediately**
- Review the application source layout and identify what the future Docker build will need.
- Check that dependencies are declared in `requirements.txt`.
- Check that database host, port, name and credentials are configurable through environment variables.
- Draft a Stage 2 readiness checklist for the later Dockerfile and two-container setup.
- Review the `.gitignore` and `.env.example` to ensure secrets and local environment files are excluded.

**Needs from Application Developer**
- Application source layout, dependencies, start command and environment-variable contract.

**May do after the first application handoff**
- Prepare a proposed Dockerfile draft on a separate branch if useful, but do not make Stage 1 depend on it.
- Report any code changes needed for portability to the Application Developer.

**Must hand over for Stage 1**
- A short portability review: required start command, dependencies, environment variables and any blockers for later containerization.

**Must not do in Stage 1**
- Do not install Docker as a prerequisite for the VM deployment.
- Do not build or run the two-container deployment as Stage 1 work.
- Do not modify the working Stage 1 deployment without coordination.

### 4.5 Kubernetes Engineer – Stage 3 preparation only

Stage 1 does not require Minikube, Kubernetes Deployments, Services or YAML manifests.

**Can start immediately**
- Check that the planned Flask application can be configured using environment variables.
- Review the application start command and identify any assumptions that would prevent running multiple application replicas later.
- Check Minikube hardware feasibility and note any resource constraints.
- Prepare a Stage 3 prerequisite checklist, without making it a dependency for Stage 1.

**Needs from Application Developer**
- Application start command, port, health endpoint and environment-variable names.

**Needs from Container Engineer later**
- The final application image name/tag and image build instructions.

**Must hand over for Stage 1**
- A brief compatibility note identifying the expected application port, health check and configuration requirements for later Kubernetes deployment.

**Must not do in Stage 1**
- Do not deploy Kubernetes or create Stage 3 resources as a condition for completing the VM.
- Do not ask the VM Engineer to install Minikube for Stage 1.

### 4.6 Integration & Measurement Lead – test design and evidence

**Can start immediately**
- Prepare the Stage 1 test checklist and evidence folder structure.
- Define how the team will measure service startup time, idle memory and disk footprint for the VM deployment.
- Agree a consistent readiness test: the service is ready when the host browser can load the quiz and the application can complete a database-backed request.
- Prepare a test record template containing date, machine specifications, measurement method, result and screenshot/log reference.
- Review the proposed architecture and identify the evidence needed to prove each Stage 1 requirement.

**Needs from Application Developer**
- Test questions grouped by category, expected answers/explanations, expected score for a known submission, result-summary behaviour and route names.

**Needs from VM Engineer**
- VM IP, VM resource allocation, deployment/start commands and service status commands.

**After the VM is integrated**
- Test the application from the host browser.
- Verify that categorized awareness questions load from PostgreSQL.
- Submit a quiz containing multiple-choice/scenario questions and verify automatic scoring.
- Verify correct/incorrect feedback and concise explanations.
- Verify the simple result summary and that the stored attempt can be retrieved.
- Record startup time, idle memory and disk space using a stated method.
- Capture evidence and report defects to the relevant specialist.

**Must hand over**
- Stage 1 test report and evidence index.
- Actual measurements only; do not estimate or invent values.
- A list of failed tests, responsible workstream and retest result.

**Measurement note**
The course's final comparison includes startup time, disk space, idle memory, behaviour when the application is stopped and effort to run four copies. During Stage 1, record the VM baseline and the measurement method. The four-model comparison is completed after the other deployment stages; do not claim a Stage 1-only result is the final comparison.

## 5. Work Sequence and Handoffs

The work is deliberately split into tasks that can start independently and integration tasks that must wait for a handoff.

### Step 1 – Agree the interface (Team Lead coordinates)
**Participants:** Team Lead, Application Developer, VM Engineer, Container Engineer, Kubernetes Engineer.

Agree and record:
- Flask port and start command.
- Database name, user, port and required environment-variable names.
- Application repository path.
- Schema and seed-data file names.
- Health-check route.
- VM host-browser access approach.

**Exit condition:** One interface contract is committed to the repository. No specialist should invent different values independently.

### Step 2 – Parallel preparation (no handoff needed yet)

| Speciality | Work that can start now | Output |
|---|---|---|
| Team Lead | Repository, scope, task board, interface meeting | Task checklist and agreed contract |
| Application Developer | Flask app, schema, seed data, local tests | Runnable app package |
| VM Engineer | VirtualBox, Ubuntu, networking, OS updates, install PostgreSQL/Nginx | Prepared VM |
| Container Engineer | Portability review and Stage 2 checklist | Container-readiness notes |
| Kubernetes Engineer | Resource feasibility and configuration review | Kubernetes-readiness notes |
| Integration & Measurement Lead | Test plan, evidence folders, measurement template | Stage 1 test/evidence plan |

### Step 3 – Application handoff (Application Developer → VM Engineer)
The Application Developer marks the handoff ready only when:
- The app starts locally.
- The database schema can be created from the supplied SQL file.
- Synthetic quiz questions can be loaded.
- A quiz can be submitted and a result stored/retrieved.
- Required environment variables and run command are documented.

The VM Engineer checks the handoff package before deployment. If anything is missing, it is returned as a specific issue rather than being silently recreated.

### Step 4 – VM deployment (VM Engineer + Application Developer)
- VM Engineer completes PostgreSQL setup, deploys Flask and configures Nginx.
- Application Developer supports application-specific errors, database queries and schema issues.
- VM Engineer owns VM, operating-system, PostgreSQL service and Nginx configuration.
- Application Developer owns application code, schema and application logic.

**Exit condition:** The service opens from the host browser through Nginx and all core quiz/database functions work.

### Step 5 – Independent validation (Integration & Measurement Lead)
- Run the test cases in Section 7.
- Record measurements and evidence.
- Return failures to the correct specialist.
- Re-test after the fix.

**Exit condition:** All required Stage 1 tests pass and evidence is stored.

### Step 6 – Stage 1 review (Team Lead)
- Check the acceptance checklist.
- Verify that the installation guide is reproducible.
- Confirm that no credentials were committed.
- Confirm the evidence is in the repository.
- Record unresolved issues and their owners.

**Exit condition:** Team agrees that Stage 1 is ready for its course checkpoint.

## 6. Detailed VM Deployment Procedure

The following sequence is the operational runbook. Exact package versions or commands may vary with the Ubuntu release used; record the commands actually executed.

### 6.1 Prepare the VM
1. Create an Ubuntu Server VM in VirtualBox.
2. Allocate CPU, RAM and disk based on the host machine's available resources; record the actual allocation.
3. Configure networking so the host can reach the VM. Select and document the chosen VirtualBox network mode.
4. Boot Ubuntu, complete initial setup and update package indexes/system packages.
5. Record the VM name, Ubuntu version, network mode and IP address.
6. From the host, verify basic reachability to the VM before proceeding.

### 6.2 Install the required services
1. Install Python 3, pip and Python virtual-environment support.
2. Install PostgreSQL server and client tools.
3. Install Nginx.
4. Verify that PostgreSQL and Nginx services are active.
5. Record package installation commands and service-status checks.

### 6.3 Configure PostgreSQL
1. Create database `securelearn_db`.
2. Create application user `securelearn_app` with a non-default password.
3. Grant the application user only the permissions required for the project database.
4. Apply the Application Developer's `schema.sql`.
5. Load the synthetic quiz questions using `seed.sql`.
6. Verify that the expected tables and quiz records exist.
7. Keep database credentials outside source control.

### 6.4 Deploy Flask
1. Copy or clone the agreed application revision into the VM.
2. Create a Python virtual environment.
3. Install dependencies from `requirements.txt`.
4. Create the runtime environment configuration using the agreed variable names.
5. Configure the database host as local to the VM (`127.0.0.1`) and use the agreed database name, user and password.
6. Start Flask bound to `127.0.0.1:5000`, not to a public interface, because Nginx is the intended entry point.
7. Test locally from inside the VM using the health route and a database-backed application route.
8. Once verified, configure a repeatable service-start method (for example, a systemd service) and document it.

### 6.5 Configure Nginx
1. Create an Nginx server configuration for the SecureLearn site.
2. Listen on the VM's HTTP port (normally port 80).
3. Proxy incoming requests to the Flask address agreed by the team (`127.0.0.1:5000` by default).
4. Validate the Nginx configuration before reloading it.
5. Reload/restart Nginx and confirm the service is active.
6. From the host computer, open `http://<VM-IP>/`.
7. Confirm that the request is served through Nginx and that Flask is not being accessed directly from the host.

### 6.6 End-to-end verification
1. Open the SecureLearn awareness page from the host browser.
2. Confirm that question categories are visible and questions load from PostgreSQL.
3. Confirm that the quiz includes multiple-choice questions and, where prepared, short scenario-based questions.
4. Submit a known set of answers and verify the score calculation (with the agreed score-out-of-100 format).
5. Confirm correct/incorrect indicators, correct answers and concise educational explanations.
6. Confirm the simple result summary shows the score and correct/incorrect counts.
7. Confirm that the attempt is saved in PostgreSQL and can be retrieved from the simple results view.
8. Restart the Flask service and Nginx; verify the service returns.
9. Restart the VM and verify that the required services start and the application remains accessible.
10. Record any limitations or failures and their fixes.

## 7. Stage 1 Test and Acceptance Checklist

| ID | Test | Expected result | Evidence |
|---|---|---|---|
| T1 | Ubuntu VM boot | VM starts successfully | VM console screenshot |
| T2 | Host-to-VM access | Host can reach the VM IP | Network settings and host test |
| T3 | Nginx service | Nginx is active and listening | Service status/config validation |
| T4 | Host browser access | `http://<VM-IP>/` opens SecureLearn | Browser screenshot |
| T5 | Flask health | Health route responds through Nginx | Browser/request output |
| T6 | Database connectivity | Flask can query PostgreSQL | Application/log evidence |
| T7 | Awareness content display | Categories and questions load from PostgreSQL | Awareness/quiz screenshot |
| T8 | Quiz evaluation | Known answers produce the expected score | Submitted quiz/result screenshot |
| T9 | Educational feedback | Correct/incorrect answers and explanations are displayed | Feedback screenshot |
| T10 | Simple result summary | Score and correct/incorrect counts are displayed | Result summary screenshot |
| T11 | Result persistence | Attempt is saved and retrievable | Database/query or results screenshot |
| T12 | Restart behaviour | Service returns after documented service/VM restart | Before/after evidence |
| T13 | Reproducibility | Another member follows the guide successfully | Reproduction checklist |
| T14 | Secret hygiene | No real password or key exists in Git | Repository review |

**Stage 1 is complete only when the core course requirements are satisfied:** Ubuntu VM exists; the service opens in the host browser through Nginx; the data store is running on the same or a second VM; and repeatable installation steps are documented.

## 8. Documentation and Repository Handoff

Use the team's existing shared repository. The Stage 1 files should be organized clearly; adapt folder names if the repository already has an agreed structure.

```text
SecureLearn/
├── app/
│   ├── Flask application source
│   ├── templates/
│   └── static/
├── database/
│   ├── schema.sql
│   └── seed.sql
├── vm/
│   ├── stage1-installation-guide.md
│   ├── nginx/
│   │   └── securelearn.conf
│   └── service/
│       └── application-service.example
├── docs/
│   └── stage1/
│       ├── architecture.md
│       ├── test-results.md
│       ├── measurements.md
│       └── evidence-index.md
├── requirements.txt
├── .env.example
└── .gitignore
```

The VM installation guide must include:
- Host and VM prerequisites, Ubuntu version and VM resource allocation.
- VirtualBox network mode and how to find the VM IP.
- Exact package installation commands.
- PostgreSQL database/user creation and schema-loading steps (never include the real password).
- Application deployment and environment-variable setup.
- Nginx configuration and validation/reload steps.
- Startup, stop, status and restart commands.
- Host-browser URL and verification procedure.
- Common errors encountered and their actual fixes.

Commit configuration templates and example files, not private environment files or real credentials. Capture screenshots as each test passes.

## 9. Stage 1 Measurement Record

Record Stage 1 measurements now as the VM baseline. Use actual observed values only.

| Measurement | Recorded value | Method / notes |
|---|---|---|
| Host computer specifications | To record | CPU, RAM, OS |
| VM allocated CPU/RAM/disk | To record | VirtualBox configuration |
| Time to start service | To measure | From start command to successful host-browser readiness test |
| VM disk space used | To measure | State whether virtual disk capacity or actual used space is reported |
| Idle memory use | To measure | Record method and whether this is guest memory or host process use |
| Behaviour when Flask is stopped | To test | Record observed availability and recovery action |
| Effort to run four app copies | Not required to complete Stage 1 | Assess in the final four-model comparison |

Do not compare VM values with other deployment models until their measurements are collected using a consistent method.

## 10. Common Issues and Ownership

| Issue | First workstream to investigate | What to check |
|---|---|---|
| Host cannot open VM IP | VM Engineer | VirtualBox network mode, VM IP, host/guest reachability and firewall |
| Nginx returns 502 Bad Gateway | VM Engineer with Application Developer | Is Flask running on the configured address/port? Is Nginx proxy target correct? |
| Flask starts but quiz route fails | Application Developer | Route logic, templates, dependencies and application logs |
| PostgreSQL connection refused | VM Engineer + Application Developer | PostgreSQL service, host/port, database/user and connection settings |
| Tables or questions are missing | Application Developer | Correct schema/seed scripts and whether they were applied |
| Quiz submits but result is not saved | Application Developer | Transaction/query logic, database permissions and logs |
| Works inside VM but not from host | VM Engineer | Nginx listener, VM IP, network mode and firewall |
| Credentials appear in Git | Team Lead coordinates immediate remediation | Remove secret from tracked files/history as appropriate, rotate the credential and verify `.gitignore`; do not merely delete it in a later commit |

When reporting an issue, include the failing step, exact error, relevant log excerpt, what changed, and the retest result. Avoid vague handoffs such as “it does not work.”

## 11. Stage 1 Completion Gate

Before declaring Stage 1 complete, confirm all of the following:

- [ ] Ubuntu Server VM created in VirtualBox and boots successfully.
- [ ] VM network configuration and IP address documented.
- [ ] PostgreSQL installed and running on the same VM.
- [ ] Database and application user created.
- [ ] Schema and synthetic quiz questions loaded.
- [ ] Flask application deployed and configured through environment variables.
- [ ] Flask connects to PostgreSQL successfully.
- [ ] Nginx configured as reverse proxy to Flask.
- [ ] SecureLearn opens from the host browser using the VM IP and Nginx.
- [ ] Awareness content is organized into relevant topic categories.
- [ ] Multiple-choice and short scenario-based questions display correctly.
- [ ] Answers are graded automatically and the score is correct.
- [ ] Correct/incorrect answers and concise educational explanations are shown.
- [ ] A simple result summary displays score and correct/incorrect counts.
- [ ] Quiz attempts are stored in PostgreSQL and can be retrieved.
- [ ] Service restart and VM restart have been tested.
- [ ] Repeatable installation guide is complete and tested by another member.
- [ ] Screenshots, logs, test results and VM baseline measurements are saved.
- [ ] No real credentials or keys are committed to the repository.
- [ ] Team Lead has reviewed the evidence and recorded Stage 1 readiness.

## 12. Boundaries: What Is Not Stage 1 Work

To avoid duplicated effort and scope confusion:
- Dockerfile creation, image building, two-container networking and persistent Docker volumes belong to Stage 2.
- Minikube, Kubernetes Deployment, Service, Pod self-healing and scaling belong to Stage 3.
- Connecting Kubernetes to the VM database and proving data survives Pod deletion belong to Stage 4.
- The Container Engineer and Kubernetes Engineer may prepare compatibility notes now, but their later deployment stages are not prerequisites for Stage 1.
- The final four-model comparison is completed after all models have been measured. Stage 1 only contributes the VM baseline.

## 13. Official Requirement vs. Team Implementation Choice

**Official course requirement:** Ubuntu VM on VirtualBox; service served through Nginx and accessible from the host browser; data store on the same or a second VM; repeatable installation steps.

**SecureLearn implementation choices in this plan:** Flask, PostgreSQL, one VM for all Stage 1 components, Nginx proxying to Flask on a local port, categorized awareness questions, multiple-choice/scenario quiz design, automatic scoring, educational explanations and a simple stored-results summary. These are the team's selected implementation details, not additional requirements imposed by the course.

**Reference concept boundary:** SecureLearn adopts the reference's awareness-content organization, quiz/evaluation approach and basic results presentation only. It does not implement the “Threat Intelligence” part of the reference title or any SOC/threat-intelligence workflow. This preserves the agreed small two-component course-project scope.

**Stage 1 success definition:** A second team member can follow the documented instructions to reproduce the working SecureLearn VM deployment, open it from the host browser through Nginx, submit a quiz, and verify that the result is stored in PostgreSQL.
