# SecureLearn — Stage 1 Deployment Execution Plan: Virtual Machine

**Stage boundary:** This document covers the separate VM deployment workstream only. It is not the application-development stage. Application handoff must be received as a separately reviewed application revision before VM deployment begins.

## Objective and acceptance target

Prepare an Ubuntu Server virtual machine using VirtualBox. Run PostgreSQL on the VM and serve the Flask application through Nginx so the application is reachable from the host browser. The selected topology is host browser → Nginx → Gunicorn/Flask → PostgreSQL on the VM.

This deployment plan does not change the application-only scope. It describes infrastructure execution after the application package has been handed off and accepted by the VM receiver.

## Preconditions

- Application handoff is accepted and identifies an immutable commit/revision.
- The application revision, dependencies, schema/seed/import commands, environment contract, startup command, and health endpoint are verified.
- VM Engineer records VirtualBox version, Ubuntu release, CPU/RAM/disk allocation, network mode, VM IP, and package versions.
- Credentials are provisioned securely and never committed.

## Responsibilities

**Application Developer:** supplies the application package, DB contract, tests, and known issues; does not own VM deployment.

**VM Engineer:** provisions Ubuntu/VirtualBox, PostgreSQL, Gunicorn service, Nginx, network access, restart behavior, runbook, and VM evidence.

**Team Lead:** tracks dependencies and receiver acceptance; does not mark deployment accepted without the full evidence gate.

## Target request and data flow

```text
Host browser → Ubuntu VM / Nginx → Gunicorn / Flask → PostgreSQL
```

Host-browser access must pass through Nginx. A direct request to Flask's port is not proof of reverse-proxy acceptance.

## Application contract

The delivered application currently records 15 Academy modules and 32 active questions (18 MCQ, 14 scenario-style) across 10 quiz categories. Confirm the exact transferred revision and its test results rather than relying on these counts alone.

## Required acceptance evidence

| ID | Acceptance criterion | Evidence |
|---|---|---|
| VM-01 | Ubuntu VM boots and its allocated resources are recorded | VM-01 boot and settings evidence |
| VM-02 | Host can reach the VM over the selected network | VM-02 network command output |
| VM-03 | PostgreSQL is running and accepts a local DB connection | VM-03 service/version output |
| VM-04 | Flask service runs and `/health` confirms DB connectivity | VM-04 health output and redacted logs |
| VM-05 | Nginx serves the app to the host browser | VM-05 `nginx -t`, listener, browser screenshot |
| VM-06 | Quiz submission works through Nginx | VM-06 workflow evidence |
| VM-07 | Stored result is retrievable after submission | VM-07 persistence evidence |
| VM-08 | Another contributor reproduces the runbook | VM-08 reproduction record |
| VM-09 | Service/VM restart behavior is verified | VM-09 restart evidence |
| VM-10 | Actual environment and resource baseline is recorded | VM-10 environment record |

Store evidence under `evidence/stage-1-vm/`. For every test record date/operator, revision, environment, command/action, expected and actual result, pass/fail, and redacted evidence.

## Acceptance gate

Stage 1 VM deployment is Accepted only when all mandatory criteria pass, the runbook is reproducible, known issues are recorded, and the receiver decision is entered in `docs/handoff_log.md`. Application-local test results alone do not satisfy this gate.
