# Stage 4 – Hybrid Workstream

Owner: Integration & Measurement Lead, supported by VM and Kubernetes Engineers.

Use the Stage 2 application image in the Stage 3 Kubernetes Deployment and connect it to PostgreSQL running on the Stage 1 VM through the VM reachable IP. Do not create a replacement database.

## Source design preserved

- Namespace: `securelearn-hybrid`.
- Deployment: `securelearn-web`, two replicas, image `securelearn-web:stage2`.
- Service: `securelearn-web-svc`, NodePort, port 80 to container port 5000.
- ConfigMap: `securelearn-config`.
- Secret: `securelearn-secrets` (values excluded from Git).
- PostgreSQL remains on the VM.

## Current Linux runtime — 2026-12-20

The current authoritative Linux VM is `192.168.73.128/24`, running PostgreSQL 18.6. The original source evidence from 2026-12-18 refers to a different observed VM address (`192.168.65.128`) and PostgreSQL 18.7; those historical records are preserved unchanged under `evidence/stage-4-hybrid/`.

The Stage 4 namespace and ConfigMap are applied. The Stage 4 Deployment is running 2/2 Ready using the source Stage 2 image, and the NodePort Service is healthy. Authenticated SQL from both Pods to the current VM database passes. The Stage 3 namespace and its original workloads remain unchanged.

The Stage 4 Secret was created from the current VM application's protected environment. Its values were neither displayed nor committed. The Deployment explicitly maps the ConfigMap and Secret keys to the application environment and constructs `DATABASE_URL` from those values.

The Deployment overrides the Stage 2 image's migration startup command and starts Gunicorn directly. The VM's legacy `schema_migrations` table has 14 rows but no `checksum` column and is owned by `postgres`. The image migration script attempts `ALTER TABLE` during startup, which fails for `securelearn_app`. The current VM schema is already provisioned; bypassing the automatic migration step avoids changing table ownership or mutating the legacy migration ledger.

## Current Linux tests

- TCP connectivity from Minikube to `192.168.73.128:5432`: passed.
- Authenticated SQL from both Stage 4 Pods to `securelearn_db` as `securelearn_app`: passed.
- `/health` from both Pods and the NodePort endpoint: HTTP 200, application and database connected.
- Deleted one Stage 4 Pod; Kubernetes recreated it and returned the Deployment to 2/2 Ready.
- A new Mobile Security quiz was submitted (attempt #3, 33/100; PostgreSQL result ID 3). Both Stage 4 application Pods were then deleted and recreated; the same result ID 3 remained retrievable from VM PostgreSQL. See evidence/stage-4-hybrid/HYB-07-quiz-persistence-after-pod-recreation-2026-12-21.md.
- Scale 2→4 reached four Ready replicas in 12.527 seconds; restored to two replicas.
- Current Pod memory, VM memory, disk and database size are recorded in `evidence/stage-4-hybrid/HYB-06-current-linux-validation-2026-12-20.md`.

## Historical source evidence

The original HYB-01 through HYB-05 records dated 2026-12-18 are retained unchanged. They document the original VM address/version, the two-Pod deployment, HTTP 200/database-connected health, eight quiz results after Pod recreation, and the source measurement set. They are not relabelled as current Linux measurements.

## Current status

The new-quiz persistence test after recreation of both application Pods is **Tested — Passed** (HYB-07). Both replacement Pods returned to 1/1 Running, and the result remained present in the VM database. The current Stage 4 technical checks are complete. Formal receiver/owner sign-off is recorded separately and must not be assumed.
