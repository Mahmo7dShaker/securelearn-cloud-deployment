# Stage 4 — Hybrid Deployment

**Source implementation:** `deployment/hybrid/` and original evidence under `evidence/stage-4-hybrid/`.

**Objective:** Run PostgreSQL on the Stage 1 Ubuntu VM. Run the Stage 2 containerized Flask application as a two-replica Deployment on the Stage 3 Minikube cluster and connect to PostgreSQL through the VM's reachable IP. Verify quiz data remains available after application Pods are deleted and recreated. Do not create a replacement database for this stage.

## Original source implementation

- Namespace: `securelearn-hybrid`.
- Deployment: `securelearn-web`, two replicas, image `securelearn-web:stage2`.
- Service: `securelearn-web-svc`, NodePort, service port 80 to container port 5000.
- ConfigMap: `securelearn-config` with production environment, `securelearn_app`, `securelearn_db`, and VM `DB_HOST`.
- Secret reference: `securelearn-secrets`, containing `POSTGRES_PASSWORD` and `SECRET_KEY`. Secret values are not stored in this repository.
- PostgreSQL remains on the VM; the Hybrid deployment does not include a PostgreSQL workload.

## Source acceptance criteria and original evidence

| ID | Criterion | Original evidence |
|---|---|---|
| HYB-01 | PostgreSQL runs on the Ubuntu VM prepared in Stage 1 | `evidence/stage-4-hybrid/HYB-01-vm-database.txt` |
| HYB-02 | Flask runs as a Deployment on Kubernetes using the Stage 2 image | `evidence/stage-4-hybrid/HYB-02-flask-deployment.txt` |
| HYB-03 | Flask uses the VM reachable IP for PostgreSQL | `HYB-03-network.txt` and `HYB-03-database-endpoint.txt` |
| HYB-04 | Quiz data remains available after Flask Pod deletion/recreation | `HYB-04-pod-recreation-persistence.txt` |
| HYB-05 | Measurements recorded for image/database size, VM memory and scaling | `HYB-05-measurements.txt` |

The original evidence was captured on 2026-12-18 and records VM IP `192.168.65.128`, PostgreSQL 18.7, two ready Pods, database-connected HTTP 200, and eight persisted quiz results after Pod recreation. Preserve those values as historical evidence; do not relabel them as measurements from the current Linux VM.

## Current Linux integration status — 2026-12-20

The authoritative Linux VM reports `192.168.73.128/24` and PostgreSQL 18.6. Stage 3 remains in namespace `securelearn`, with `flask-app` and an in-cluster `postgres` Deployment. Stage 4 is isolated under `securelearn-hybrid` and retains the source names `securelearn-web` and `securelearn-web-svc`. The Hybrid ConfigMap points to `192.168.73.128`.

The Stage 4 namespace, ConfigMap, Deployment and Service are applied. The Deployment is running 2/2 Ready using `securelearn-web:stage2`. Authenticated SQL from both Stage 4 Pods to `securelearn_db` as `securelearn_app` on the VM passes. The NodePort health endpoint returns HTTP 200 with application and database connected. Stage 3 workloads remain unchanged.

The Deployment explicitly maps ConfigMap and Secret keys into the application environment and constructs `DATABASE_URL`. It overrides the Stage 2 image's automatic migration startup command and starts Gunicorn directly. The VM's legacy `schema_migrations` table contains 14 rows but no `checksum` column and is owned by `postgres`; the image migration script attempts `ALTER TABLE` at startup, which fails for `securelearn_app`. The VM schema is already provisioned, so bypassing the automatic migration step avoids changing table ownership or mutating the legacy migration ledger.

Both Stage 4 Pods were deleted together and replaced; the new quiz result (`id=3`) was retrieved from the VM-hosted PostgreSQL database after replacement. The application screenshot shows Mobile Security attempt #3 with score 33/100, submitted at 2026-12-21 00:22:48.837079. The replacement Deployment returned to two Ready Pods. The same database result remained present after both Pods were recreated. See `evidence/stage-4-hybrid/HYB-07-quiz-persistence-after-pod-recreation-2026-12-21.md`. Scaling 2→4 reached four Ready replicas in 12.527 seconds; the deployment was restored to two. NodePort route checks returned `/` 200, `/login` 200, `/quiz` 302 (expected authentication redirect), and `/health` 200. Current Pod memory, VM memory, disk and database size are recorded in `evidence/stage-4-hybrid/HYB-06-current-linux-validation-2026-12-20.md`.

## Safe deployment and operation

1. Confirm the VM address and Minikube Pod egress source immediately before deployment.
2. Keep PostgreSQL bound only to loopback and the current VM interface; restrict `pg_hba.conf` and firewall access to the measured source.
3. Keep database credentials and signing key only in Kubernetes Secret `securelearn-hybrid/securelearn-secrets`.
4. Validate manifests using `kubectl kustomize deployment/hybrid` and API server dry-run before applying.
5. Verify authenticated SQL, `/health`, quiz persistence, Pod recreation and retrieval of the same result ID.

## Acceptance status

The new-quiz persistence test is now **Tested — Passed**. A new Mobile Security attempt was submitted, stored as PostgreSQL result ID 3, and retrieved after both Stage 4 application Pods were deleted and recreated. Both replacement Pods reached `1/1 Running`; the final NodePort health check was confirmed successful. Full details and redacted evidence are in `evidence/stage-4-hybrid/HYB-07-quiz-persistence-after-pod-recreation-2026-12-21.md`.

A further controlled app-tier stop/recovery test was completed on 2026-12-21: scaling Stage 4 to zero removed both Pods and the NodePort returned HTTP 000; scaling back to two restored two Ready Pods in 12.812 seconds. The health endpoint returned HTTP 200 with database connected, and result ID 3 remained present. PostgreSQL on the VM was not stopped. Current 2→4 scale test took 13.005 seconds. Details are recorded in evidence/measurements/MEAS-2026-12-21-four-model-runtime-snapshot.md.

Technical Stage 4 checks recorded in this repository are complete. Formal owner/receiver or teaching-assistant acceptance is a separate sign-off and must not be claimed until it is actually given.
