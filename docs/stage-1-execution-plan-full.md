# SecureLearn — Stage 1 Execution Plan: Virtual Machine

**Project:** One Service, Four Ways
**Stage:** 1 — Virtual Machine
**Team structure:** Seven contributors across six core workstreams; Amr Ayman owns Kubernetes, supported by Sama Seraj
**Application stack:** Python Flask, PostgreSQL, Ubuntu Server, VirtualBox, Nginx

---

## 1. Purpose and Stage 1 Target

This document is the execution guide for Stage 1 only. It defines the work, sequence, dependencies, handoff files, integration checks, and acceptance evidence for the project workstreams.

The target is one SecureLearn deployment on an Ubuntu Server virtual machine created in VirtualBox. The Flask application is intended to be served through Nginx and accessed from the host computer's browser. PostgreSQL is planned on the same VM for this stage. Installation and configuration steps must be reproducible by another contributor.

### Stage 1 acceptance requirements

1. Create an Ubuntu virtual machine using VirtualBox.
2. Install the service and serve it through Nginx so it opens in the host browser.
3. Run the data store on the same VM or on a second VM.
4. Document installation steps so another person can repeat them.

The selected Stage 1 target is one Ubuntu VM containing Nginx, Flask/Gunicorn, and PostgreSQL. This target is not accepted until the deployment checks and evidence are complete.

### 1.1 Application scope

SecureLearn provides cybersecurity-awareness learning content, multiple-choice and short scenario-based quiz questions, automatic scoring, concise explanations, and a simple saved-results view.

The reference concept's threat-intelligence functions are explicitly out of scope. No live feeds, IOC lists/lookups, threat actor tracking, vulnerability prioritization, SIEM/SOC dashboard, MITRE ATT&CK mapping, or alert correlation will be developed. Authentication, user profiles, advanced analytics, charts, and recommendation engines are also excluded.

## 2. Target Request and Data Flow

A user opens the VM address in the host browser. Nginx receives the HTTP request and forwards it to Gunicorn/Flask. Flask reads awareness questions from PostgreSQL, validates submitted answers, calculates a score, returns answer explanations, and stores the result.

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
        | reverse proxy to loopback
        v
Gunicorn / Flask (127.0.0.1:5000)
        |
        | local database connection
        v
PostgreSQL (127.0.0.1:5432)
```

The browser must access the service through Nginx. Accessing Flask directly through port 5000 is not sufficient evidence that the reverse-proxy requirement has been met.

## 3. Application Contract

The current application includes:
- Security Academy with 15 learning modules.
- 32 active quiz questions across 10 categories.
- 14 scenario-style questions and 18 direct knowledge MCQs.
- Topic selection and short quizzes (currently 3–4 questions per category, maximum 10).
- Server-side validation and scoring out of 100.
- Correct/incorrect feedback, correct answer, and educational explanation.
- Anonymous attempt persistence and retrieval of the latest 100 attempts.

The current implementation and route contract are described in docs/application-handoff.md and README.md. Do not use older seed counts as the current content baseline.

## 4. Workstream Responsibilities and Dependencies

### Application Developer
- Deliver the runnable application source, dependencies, schema, seed, content importer, environment contract, startup command, and health endpoint.
- Provide local unit/integration test evidence and known limitations.
- Do not provide production credentials in the handoff.

### VM Engineer
- Prepare Ubuntu Server in VirtualBox and record actual VM resources/network details.
- Install Python runtime, PostgreSQL, and Nginx.
- Configure PostgreSQL for local application access.
- Deploy the agreed application revision and configure its protected environment.
- Configure Nginx as reverse proxy to Gunicorn/Flask.
- Verify host-browser access and persistence/restart behavior.
- Save actual evidence and record issues.

### Team Lead
- Track dependencies and handoff acceptance.
- Ensure the VM runbook, test results, measurements, and evidence are maintained.
- Do not mark Stage 1 accepted without the completion gate.

### Other workstreams
Container and Kubernetes workstreams may prepare tooling and draft configuration in parallel. Their final application deployment work is not a prerequisite for Stage 1. Hybrid integration depends on the accepted VM database/network and later image/cluster handoffs.

## 5. Prerequisites and Environment Record

Before installation, record:
- Host OS and hardware.
- VirtualBox version.
- Ubuntu Server release.
- VM name and allocated CPU, RAM, and disk.
- VirtualBox network mode.
- VM IP address and host reachability method.
- Application commit SHA or exact source revision.
- Python, PostgreSQL, and Nginx versions.
- Test date/operator.

Do not invent values. If a value is unavailable, record Not recorded until measured.

## 6. Detailed VM Deployment Procedure

Use the operational runbook in deployment/vm/ubuntu-setup.md and database instructions in deployment/vm/postgresql-setup.md.

The runbook covers:
1. Ubuntu preparation and package installation.
2. Service account and application placement.
3. PostgreSQL role/database creation.
4. Schema, seed, and current awareness-content import.
5. Python dependencies and protected runtime environment.
6. Gunicorn systemd service.
7. Nginx reverse proxy configuration.
8. Host-browser and restart verification.

Record the exact commands actually executed, not merely the commands copied from this guide.

## 7. Stage 1 Test and Acceptance Checklist

The authoritative Stage 1 acceptance IDs, verification steps, and evidence paths are maintained in docs/stages/stage-1-vm.md and docs/requirements-traceability-matrix.md. Use those VM-01 through VM-10 criteria as the acceptance baseline. The checklist below is a supporting operational checklist; it does not create additional proposal requirements.

| ID | Test | Expected result | Evidence |
|---|---|---|---|
| VM-01 | Ubuntu VM boot | VM starts successfully | VM console evidence |
| VM-02 | Host-to-VM access | Host can reach the VM IP | Network settings and host test |
| VM-03 | PostgreSQL service | PostgreSQL active and local connection works | Service status and DB query |
| VM-04 | Nginx service | Nginx active and configuration valid | nginx -t and service status |
| VM-05 | Host browser access | Host opens SecureLearn through Nginx | Browser screenshot and HTTP result |
| VM-06 | Application health | Health route reports database connected | Request output/log |
| VM-07 | Academy and quiz content | Current modules/categories/questions load | Browser evidence |
| VM-08 | Quiz evaluation | Known answers produce expected score | Submission/result evidence |
| VM-09 | Educational feedback | Correct/incorrect answers and explanations appear | Result screenshot |
| VM-10 | Result persistence | Attempt is saved and retrievable | Database query/result view |
| VM-11 | Restart behavior | Service and VM recover as documented | Before/after logs and screenshots |
| VM-12 | Reproducibility | Another contributor follows the guide | Reproduction record |
| VM-13 | Secret hygiene | No real password/key is committed | Repository scan/review |

Stage 1 is not complete until all applicable checks pass, evidence is saved, open issues are documented, and the receiver/reviewer records acceptance.

## 8. Documentation and Evidence

Store Stage 1 evidence under evidence/stage-1-vm/. Each evidence item must include:
- Test ID and objective.
- Environment and application revision.
- Exact command/action.
- Expected result.
- Actual result.
- Date/operator.
- Screenshot/log path.
- Pass/fail and known limitations.

The current application-local smoke-test document is developer-workstation evidence only. It is not VM/Nginx acceptance evidence.

## 9. Proposal-Defined Evaluation Measurements

The latest proposal requires comparison using five dimensions. Stage 1 contributes the VM baseline for each applicable dimension; actual values must be measured, not estimated.

| Measurement | Recorded value | Method / evidence |
|---|---|---|
| Service start-up time | Not measured | Time service start to successful readiness; evidence/measurements/startup-times.csv |
| Disk space used | Not measured | Record actual VM disk use and measurement boundary; evidence/measurements/disk-usage.csv |
| Idle memory consumption | Not measured | Record guest vs host boundary and idle period; evidence/measurements/idle-memory.csv |
| Behaviour when application is stopped | Not tested | Stop application service, record endpoint/data/recovery; evidence/measurements/stop-behaviour.md |
| Effort to run four application copies | Not measured | Record commands, manual steps and elapsed time; evidence/measurements/four-copies-effort.csv |

Do not substitute unmeasured values or compare unlike measurement boundaries. See docs/measurements.md for the common protocol.
## 10. Common Issues and Ownership

| Issue | First workstream | Checks |
|---|---|---|
| Host cannot open VM IP | VM Engineer | VirtualBox network mode, VM IP, firewall |
| Nginx returns 502 | VM Engineer + Application Developer | Gunicorn status, bind address, Nginx proxy target |
| Application route fails | Application Developer | Route logic, templates, dependencies, logs |
| PostgreSQL connection refused | VM Engineer + Application Developer | Service, host/port, role/database, connection settings |
| Tables or questions missing | Application Developer | Schema, seed, content importer, target database |
| Quiz result not saved | Application Developer | Transaction/query logic, DB permissions, logs |
| Works inside VM but not from host | VM Engineer | Nginx listener, VM IP, network mode, firewall |
| Credentials appear in Git | Team Lead coordinates remediation | Revoke/rotate, remove exposure, scan repository and history |

Issue reports must include the failing step, exact error, relevant redacted log excerpt, changes attempted, and retest result.

## 11. Stage 1 Completion Gate

- [ ] Ubuntu Server VM created in VirtualBox and boots.
- [ ] VM network configuration and IP address recorded.
- [ ] PostgreSQL installed and running on the same VM.
- [ ] Database and application role created with protected credentials.
- [ ] Schema, seed, and current awareness content loaded.
- [ ] Flask application deployed with environment-based configuration.
- [ ] Flask connects to PostgreSQL successfully.
- [ ] Nginx configured as reverse proxy to Gunicorn/Flask.
- [ ] SecureLearn opens from the host browser using the VM IP and Nginx.
- [ ] Academy and category quiz content load correctly.
- [ ] Quiz answers are validated and scored correctly.
- [ ] Result explanations and stored-attempt retrieval work.
- [ ] Service restart and VM restart have been tested.
- [ ] Another contributor has reproduced the installation.
- [ ] Screenshots, logs, test results, and VM measurements are saved.
- [ ] No real credentials or keys are committed.
- [ ] Receiver/reviewer acceptance is recorded.

## 12. Boundaries: Work Owned by Later Stages

- Dockerfile/image building, two-container networking, and persistent Docker volumes belong to Stage 2.
- Minikube, Kubernetes Deployment/Service, Pod self-healing, and scaling belong to Stage 3.
- Connecting Kubernetes to the VM database and proving persistence after Pod deletion belong to Stage 4.
- The final four-model comparison is completed after all models have been measured. Stage 1 contributes only the VM baseline.

## 13. Project Requirement vs. Implementation Choice

**Stage 1 acceptance requirement:** Ubuntu VM on VirtualBox; service served through Nginx and accessible from the host browser; data store on the same or a second VM; repeatable installation steps.

**SecureLearn implementation choices:** Flask, PostgreSQL, one VM for Stage 1 components, Nginx proxying to Gunicorn/Flask on loopback, categorized awareness questions, multiple-choice/scenario quiz design, automatic scoring, educational explanations, and anonymous saved results.

**Reference concept boundary:** SecureLearn adopts the reference's awareness-content organization, quiz/evaluation approach, and basic results presentation only. It does not implement threat-intelligence or SOC workflows.

**Stage 1 success definition:** Another contributor can follow the documented instructions to reproduce the VM deployment, open it from the host browser through Nginx, submit a quiz, and verify that the result is stored in PostgreSQL.
