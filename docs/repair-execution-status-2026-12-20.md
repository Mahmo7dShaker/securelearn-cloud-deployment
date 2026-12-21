# SecureLearn Repair Execution Status — 2026-12-20

## Execution model

The Linux Ubuntu VM is the authoritative development and deployment environment. The Windows checkout is the secondary test client. Stage 4 source material was taken only from `C:\Users\mahmo\Downloads\New folder (4)` and integrated without replacing other deployment stages.

## Stage 4 source integration

- Preserved the source Stage 4 topology and names: namespace `securelearn-hybrid`, Deployment `securelearn-web`, image `securelearn-web:stage2`, Service `securelearn-web-svc`.
- Added Namespace and ConfigMap resources; current Linux ConfigMap points to `192.168.73.128`.
- Created `securelearn-hybrid/securelearn-secrets` from the VM application's protected environment. Values were not displayed or committed.
- Explicitly mapped ConfigMap/Secret keys and constructed `DATABASE_URL` in the Deployment.
- Overrode the image's automatic migration startup command and starts Gunicorn directly. The VM's existing migration ledger has 14 rows but no checksum column and is owned by `postgres`; the application role cannot perform the image's automatic `ALTER TABLE`. The existing VM schema is already provisioned.
- Preserved original architecture and placement rationale, Stage 4 planning documentation and source evidence HYB-01 through HYB-05 without rewriting historical timestamps, IP address or PostgreSQL version.
- Added Kustomize validation and current Linux evidence HYB-06.

## Historical source environment versus current Linux environment

The source Stage 4 evidence is dated 2026-12-18 and records VM IP `192.168.65.128`, PostgreSQL 18.7, two `securelearn-web` Pods, and eight persisted quiz results after Pod recreation.

The current authoritative Linux VM was observed on 2026-12-20 at `192.168.73.128/24`, running PostgreSQL 18.6. Current Stage 3 remains in namespace `securelearn`. Stage 4 is isolated in namespace `securelearn-hybrid` and uses the current VM address. The two environments are not conflated.

## Validation performed on current Linux

- Kustomize render and Kubernetes API server dry-run validation passed.
- Stage 4 namespace, ConfigMap, Deployment and Service applied.
- Stage 4 Deployment is 2/2 Ready with `securelearn-web:stage2`; Stage 3 remains 2/2 Flask and 1/1 PostgreSQL.
- TCP connectivity and authenticated SQL from both Stage 4 Pods to VM PostgreSQL passed.
- `/health` HTTP 200 from both Pods and NodePort. `/` 200, `/login` 200, `/quiz` 302 (expected authentication redirect).
- Both Stage 4 Pods deleted together and replaced; the same pre-existing result ID 2 remained retrievable from VM PostgreSQL and row count stayed 2. No new quiz result was inserted in this test.
- Scale 2→4 reached four Ready replicas in 12.527 seconds and was restored to two.
- Current Pod memory, VM memory/disk, DB size and image content size are recorded in `evidence/stage-4-hybrid/HYB-06-current-linux-validation-2026-12-20.md`.

## Follow-up verification — 2026-12-21

- Submitted a new Mobile Security quiz through the Stage 4 application. The UI showed attempt #3 and score 33/100.
- PostgreSQL result ID 3 was returned by the database query with status submitted.
- Deleted both Stage 4 application Pods and waited for the Deployment rollout. Two replacement Pods reached 1/1 Running.
- Queried PostgreSQL again and confirmed that result ID 3 remained present after both Pods were recreated.
- The user confirmed the final health check succeeded. Detailed redacted evidence is recorded in evidence/stage-4-hybrid/HYB-07-quiz-persistence-after-pod-recreation-2026-12-21.md.

## Remaining work

- Complete the controlled four-model measurements and update Table 7.
- Update the final technical report, presentation and backup video using verified results.
- Complete the team contribution statement and confidential peer evaluations using the approved proposal roster.
- Obtain any required receiver/reviewer sign-offs; do not invent approvals.
- Run final repository checks and synchronize the Windows checkout before the user authorizes GitHub publication.
