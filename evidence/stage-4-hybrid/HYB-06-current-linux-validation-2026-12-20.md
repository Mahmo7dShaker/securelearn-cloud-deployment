# Current Linux Stage 4 Validation — 2026-12-20

This record is separate from the original Stage 4 evidence captured on 2026-12-18. It describes the current authoritative Linux VM and current Minikube cluster.

## Runtime identity

- VM interface: `ens33`, address `192.168.73.128/24`.
- VM PostgreSQL: 18.6, cluster `18/main`, port 5432; `listen_addresses=127.0.0.1,192.168.73.128`.
- Current Minikube context: `minikube`; Stage 3 namespace `securelearn` remains `flask-app` 2/2 and `postgres` 1/1.
- Stage 2 image `securelearn-web:stage2` is present in Minikube's image cache.

## Stage 4 implementation integrated

- Namespace `securelearn-hybrid`.
- Deployment `securelearn-web`, two replicas, image `securelearn-web:stage2`.
- Service `securelearn-web-svc`, NodePort 80 to container port 5000; assigned NodePort `31603`.
- ConfigMap `securelearn-config` points to VM address `192.168.73.128`, database `securelearn_db`, role `securelearn_app`.
- Secret `securelearn-secrets` created from the current VM application's protected environment; values were not printed or committed.
- Deployment explicitly maps ConfigMap and Secret keys to environment variables and constructs `DATABASE_URL`.
- Deployment overrides the image's migration startup command and starts Gunicorn directly. Reason: the Stage 1 VM database has a legacy `schema_migrations` table with 14 rows but no `checksum` column; the table is owned by `postgres`, and `securelearn_app` cannot perform the image's automatic `ALTER TABLE`. The current VM schema is already provisioned, so the Hybrid application starts without attempting to mutate the legacy ledger.

## Current Linux functional tests

- TCP connection from a Stage 3 Flask Pod to `192.168.73.128:5432`: passed.
- Authenticated SQL from both Stage 4 Pods to VM PostgreSQL: passed; database `securelearn_db`, role `securelearn_app`, PostgreSQL 18.6.
- `/health` from both Stage 4 Pods: HTTP 200, application `ok`, database `connected`.
- NodePort `http://192.168.49.2:31603/health`: HTTP 200.
- Route checks through the NodePort: `/` HTTP 200, `/login` HTTP 200, `/quiz` HTTP 302 (expected authentication redirect), `/health` HTTP 200.
- Both Stage 4 Pods were deleted together. Kubernetes recreated two replacement Pods and returned the Deployment to 2/2 Ready.
- The same pre-existing quiz result (`id=2`, `quiz_id=1`, `score_percent=0`, `submitted_at=2026-12-12 22:36:48.457579`) was retrieved before and after deletion/recreation. The VM database row count remained 2. This verifies persistence across replacement of both application Pods. No new quiz result was inserted in this check.
- Scale 2→4 reached four Ready replicas in 12.527 seconds; the deployment was restored to two replicas. NodePort health returned HTTP 200 during the scale-out check.
- Final idle Pod cgroup memory snapshots: 87,003,136 and 87,543,808 bytes (approximately 83.0 and 83.5 MiB).
- VM memory snapshot: 4.1 GiB total, 2.4 GiB used, 1.7 GiB available. Root filesystem: 30 GiB total, 23 GiB used, 5.7 GiB available (80%).
- Current VM PostgreSQL database size: 10 MB.
- Current Minikube containerd image listing reports `securelearn-web:stage2` content size 51.2 MB. The source HYB-05 evidence from 2026-12-18 reported 209 MB disk usage and 50.9 MB content size; preserve it as historical measurement.

## Final runtime status

Stage 4 is running 2/2 Ready and authenticated to the current Linux VM PostgreSQL. NodePort routes, scale-out and same-result persistence after deleting/recreating both Pods passed. Stage 3 remained unchanged at `flask-app` 2/2 and `postgres` 1/1. Remaining acceptance work: submit a new quiz through the application and verify that new result after Pod recreation, and obtain final owner/receiver acceptance. The current-Linux runtime checks in this file do not rewrite or replace the historical source evidence.
