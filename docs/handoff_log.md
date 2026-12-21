# Handoff Log

Record every formal transfer between team members. A sender's completion note is not receiver acceptance; the receiver must record an explicit decision.

## Stage 2 – Container Engineer to Kubernetes Engineer

- **Stage:** Stage 2 – Docker deployment; runtime artifact handoff to Stage 3.
- **Sender / role:** Yousif Alaa – Container Engineer workstream.
- **Receiver / role:** Amr – Kubernetes Engineer.
- **Deliverable and repository path:**
  - Application image recipe: `deployment/docker/Dockerfile`.
  - Compose topology: `docker-compose.yml`.
  - Runtime/evidence contract: `evidence/stage-2-docker/README.md`.
  - Formal receiver instructions: `handoff/kubernetes-engineer/README.md`.
  - Test outputs: `evidence/stage-2-docker/27-unit-tests.txt` through `29-integration-test.txt`.
- **Commit / image tag:** Source branch `stage2-docker`; handoff image tag `securelearn-web:stage2`. The image built in the Linux validation environment had image ID `sha256:b16e5da660c2d39f7930c742a561073dcd1de979cf7a7be54addfc6f03e48598`. Rebuild from the committed Dockerfile on the receiving Minikube host if this exact local image is not available there.
- **Configuration and commands supplied:**
  - Container port: `5000`; app command: `gunicorn --bind 0.0.0.0:5000 "app:create_app()"`.
  - Runtime user: `appuser`, UID 10001.
  - Required app environment: `DATABASE_URL`, `SECRET_KEY`, `APP_ENV=production`.
  - Health endpoint: `GET /health`; connected response is HTTP 200 and `{"application":"ok","database":"connected"}`.
  - Load locally built image on Minikube host using `minikube image load securelearn-web:stage2`; use `imagePullPolicy: IfNotPresent`.
  - The Compose database DNS name `db` is not automatically valid in Kubernetes. Set `DATABASE_URL` to the actual Kubernetes Service DNS name for PostgreSQL. Inject secrets with a Kubernetes Secret.
- **Tests run and result (2026-12-06):**
  - Docker Compose configuration validation: passed.
  - Docker Compose web and PostgreSQL services: both healthy.
  - Unit tests: 14 passed.
  - Smoke test: passed (health, home, quiz, scenario content and history routes).
  - Integration smoke test inside the web container: passed; GET routes returned 200, quiz submission/result and persistence checks passed, and invalid CSRF/tampered snapshots/unexpected fields were rejected.
  - Health endpoint: HTTP 200, application and database connected.
  - PostgreSQL readiness: passed.
  - Previously captured persistence tests show result retention after Compose restart and database-container recreation without deleting the named volume.
- **Evidence path:** `evidence/stage-2-docker/`, including numbered runtime artifacts `23`–`29` and the existing screenshots under `سكرينات/`.
- **Open issues / receiver actions:**
  - Kubernetes Engineer must build or load the image on the Minikube host, configure the Kubernetes database Service DNS and Kubernetes Secret, and verify the Pod health/readiness probes.
  - The exact Stage 2 image digest is local to the Linux Docker Engine unless pushed to a registry; no Docker Hub publication is claimed.
  - Receiver acceptance has not yet been recorded.
- **Receiver decision:** Pending – Kubernetes Engineer to reproduce image loading/deployment and record Accepted / Rejected / Accepted with issues.
- **Date:** 2026-12-06.
- **Next owner / action:** Amr – implement Stage 3 manifests using the supplied runtime contract, then record the actual image digest used, deployment test results and acceptance.

## Stage 2 – final verification refresh (2026-12-06)

- **Stage:** Stage 2 – Docker verification refresh on the Linux checkout.
- **Sender / role:** Team Lead / verification.
- **Receiver / role:** Container Engineer and Kubernetes Engineer (runtime contract reference).
- **Deliverable and repository path:** Root `README.md`, `evidence/stage-2-docker/README.md`, and `handoff/container-engineer/README.md`; no deployment manifest or application runtime code changed.
- **Commit / image tag:** Image tag `securelearn-web:stage2`; observed image ID remains `sha256:b16e5da660c2d39f7930c742a561073dcd1de979cf7a7be54addfc6f03e48598`. The Dockerfile content already matches the committed version on `stage2-docker`; no duplicate Dockerfile commit was necessary.
- **Configuration and commands supplied:** Existing `.env` retained locally with mode 664; no secret values copied into evidence. Compose configuration validated with `docker compose config --quiet`.
- **Tests run and result (2026-12-06):** Both Compose services healthy; `/health` returned HTTP 200 with application and database connected; PostgreSQL `pg_isready` passed; 14 unit tests passed in existing `.venv` (Python 3.14.4 / pytest 9.2.0); repository smoke test passed; integration smoke test passed including route checks, submission, persistence and security rejection checks.
- **Environment caveats:** Windows checkout was online but its Docker Desktop Linux Engine was unavailable, and no Windows `.env` was present; no Compose run was attempted there. The production web image does not include pytest or the `tests/` directory, so unit/smoke tests were run from the repository environment. An initial attempt to invoke pytest inside the image and smoke script inside `/app` was not counted as a passing test.
- **Evidence path:** Existing text evidence `evidence/stage-2-docker/23-final-compose-ps.txt`–`29-integration-test.txt`; the prior transcript files were not overwritten because this revalidation did not capture fresh output files. Existing screenshots under `سكرينات/` are dated 2026-12-05; no new screenshot was captured in this session.
- **Open issues:** `tests/validate_seed.py` remains unverified against a disposable database. Kubernetes receiver acceptance remains pending. No registry push is claimed.
- **Receiver decision:** Pending Kubernetes Engineer validation.
- **Date:** 2026-12-06.
- **Next owner / action:** Kubernetes Engineer to load/rebuild the image on the Minikube host, validate probes and DB Service DNS, and record acceptance.

## Entry template

- **Stage:**
- **Sender / role:**
- **Receiver / role:**
- **Deliverable and repository path:**
- **Commit / image tag:**
- **Configuration and commands supplied:**
- **Tests run and result:**
- **Evidence path:**
- **Open issues:**
- **Receiver decision:** Accepted / Rejected / Accepted with issues
- **Date:**
- **Next owner / action:**

## Stage 2 – local validation refresh

- **Stage:** Stage 2 – Docker verification refresh.
- **Sender / role:** Team Lead / local validation run.
- **Receiver / role:** Project repository maintainers; Kubernetes Engineer receives the runtime contract above.
- **Deliverable and repository path:** Test outputs in `evidence/stage-2-docker/23-final-compose-ps.txt` through `29-integration-test.txt`; updated `README.md` and Stage 2 evidence index.
- **Commit / image tag:** Pre-commit validation on `stage2-docker`; local image tag `securelearn-web:stage2`.
- **Configuration and commands supplied:** `docker compose config --quiet`; `.env` uses locally generated `POSTGRES_PASSWORD`, `SECRET_KEY`, and `APP_ENV=production`; secrets remain ignored by Git.
- **Tests run and result (2026-12-06):** Compose config passed; Compose services healthy; health endpoint HTTP 200; PostgreSQL ready; 14 unit tests passed; smoke test passed; integration smoke test passed.
- **Evidence path:** `evidence/stage-2-docker/23-final-compose-ps.txt`–`29-integration-test.txt`.
- **Open issues:** A new screenshot could not be captured in the Linux session because screenshot/browser capture utilities were unavailable. Existing 2026-12-05 screenshots are retained and explicitly identified as prior evidence. The seed validator remains unverified against a disposable database.
- **Receiver decision:** Not applicable to this validation refresh; Kubernetes acceptance remains pending.
- **Date:** 2026-12-06.
- **Next owner / action:** Team Lead to commit/push the verified changes and synchronize the Windows branch; Kubernetes Engineer to perform receiver-side image/deployment acceptance.


## Stage 1 / VM database foundation — verification update (2026-12-12)

- **Stage:** Stage 1 VM database prerequisite and application schema upgrade; this does not constitute full Stage 1 VM application acceptance.
- **Sender / role:** Team Lead / verification.
- **Receiver / role:** Stage 1 reviewer and application operator.
- **Deliverable and repository path:** `evidence/stage-1-vm/00-vm-environment-inspection.md`, `evidence/stage-1-vm/01-database-migrations-and-validation.md`, `scripts/migrate_vm.sh`.
- **Revision:** Local main revision `c793c8a` (database visibility migration correction and VM migration runner).
- **Database change:** Existing `securelearn_db` retained; pre-migration custom-format backup validated; all 14 repository SQL migrations applied and recorded in `schema_migrations`. Existing 44 questions, 15 lessons, 1 quiz result and 4 result answers remained intact.
- **Tests:** 141 unit tests passed; Admin integration and LMS progress integration passed in disposable schemas; content import/idempotency and compile checks passed. Migration check skipped because optional original handoff schema is absent.
- **Security:** No credential values committed. Seeded account credential rotation remains required before public exposure.
- **Evidence:** `evidence/stage-1-vm/01-database-migrations-and-validation.md`.
- **Open issues:** Nginx and persistent Gunicorn/Flask service are not deployed; host-browser quiz/persistence and reboot tests remain open. Disk free space was approximately 469 MB (98% used) at that historical checkpoint.
- **Receiver decision:** Pending — database migration/test evidence is recorded; full VM deployment is not offered for acceptance.
- **Date:** 2026-12-12.
- **Next owner / action:** Resolve VM storage safely, rotate seeded credentials, deploy Flask/Gunicorn and Nginx, test from Windows host, and obtain explicit virtualization-platform approval.


## Stage 1 VM disk expansion and pre-deployment verification (2026-12-12)

- **Stage:** Stage 1 VM — disk capacity recovery and application pre-deployment.
- **Sender / role:** Team Lead / verification.
- **Receiver / role:** Stage 1 reviewer and VM operator.
- **Deliverables:** `evidence/stage-1-vm/02-disk-expansion-and-app-predeployment.md`, `scripts/deploy_vm.sh`, updated `docs/stages/stage-1-vm.md` and `deployment/vm/README.md`.
- **Disk result:** VMware disk and Ubuntu root partition/filesystem now 30 GB; approximately 9.9 GB free and 65% usage.
- **Application checks:** Flask production-mode test client returned HTTP 200 for homepage and `/health`; health response confirmed PostgreSQL connected. Existing DB `securelearn_db`, role `securelearn_app`, PostgreSQL 18.6.
- **Deployment status:** Script syntax validation passed. Nginx/systemd deployment script has not yet been run with root privileges; Windows-host browser test and quiz-result persistence remain open.
- **Security:** Existing environment values were not printed or committed. Script creates a root-owned protected environment file from the existing environment. HTTP only; TLS not configured.
- **Receiver decision:** Pending.
- **Next owner / action:** Run `sudo bash scripts/deploy_vm.sh` from the repository root, then verify service status and Windows-host access.


## Stage 2 — final Docker runtime acceptance and local image handoff (2026-12-12)

- **Stage:** Stage 2 — Docker deployment; final acceptance of the committed Docker configuration and local image artifact.
- **Sender / role:** Team Lead / final verification.
- **Receiver / role:** Kubernetes Engineer (Amr) — local image archive supplied; receiver-side Kubernetes acceptance remains pending.
- **Source:** Clean source archive from `main`, commit `caf6dac7e7157a2f203866efe3ca1437b1ac2a6c`. The source `scripts/migrate.py` blob was verified against `main`. The active Windows checkout's unrelated modifications and untracked fixtures were excluded and left untouched.
- **Docker environment:** Docker Engine 29.8.1; Compose v5.5.1; `linux/amd64`.
- **Runtime verification:** Compose configuration passed with a disposable environment file; image build passed; configured `postgres:17-alpine` ran PostgreSQL 17.12; app and DB containers healthy; 14 migration ledger rows; `GET /health` returned HTTP 200 with database connected; homepage HTTP 200; guest learner route HTTP 302; app ran as non-root `appuser`.
- **Persistence verification:** A disposable marker remained in the named volume after database container recreation and after application container recreation. Both containers received new container IDs and returned healthy; application health and homepage continued to pass.
- **Image:** `securelearn-web:stage2-main-caf6dac-acceptance-20261212`; image ID / local digest `sha256:a24d8ea6279917f172535afffdf746e90f71f2df77027da9e9ed01bd283c5055`.
- **Local handoff artifact:** `Downloads/SecureLearn-Stage2-Handoff-20261212/securelearn-web-stage2-main-caf6dac-acceptance-20261212.tar`; SHA-256 `A65515337A2CA115D934FFDD1A4CAB676CA519447963B8D306D9207150DBA5E9`; load with `docker load -i securelearn-web-stage2-main-caf6dac-acceptance-20261212.tar`.
- **Evidence:** `evidence/stage-2-docker/31-final-main-acceptance-2026-12-12.md`.
- **Receiver decision:** Pending — receiver must obtain the TAR archive, verify the SHA-256, load the image on the Minikube host, configure Kubernetes database Service DNS and Secret, validate Pod probes, and explicitly record Accepted / Rejected / Accepted with issues.
- **Registry status:** No external registry push was performed. The local archive is the image handoff artifact; do not describe it as a published registry image.
- **Stage decision:** Stage 2 Docker runtime acceptance is **Accepted**. Stage 3 Kubernetes and Stage 4 Hybrid remain unaccepted.
- **Date:** 2026-12-12.
- **Next owner / action:** Amr — complete receiver-side image transfer and Stage 3 deployment validation, then record the actual Kubernetes image digest and receiver decision.


## Stage 3 — final acceptance request (2026-12-20)

- **Stage:** Stage 3 — Kubernetes deployment.
- **Sender / role:** Team Lead / repair verification.
- **Receiver / role:** Amr — Kubernetes Engineer; Integration & Measurement Lead.
- **Revision:** Linux VM and Windows test checkout were aligned to `main` at the start of the repair session. New hybrid overlay and repair scripts are currently uncommitted local changes.
- **Runtime evidence rechecked:** Minikube node Ready; Flask Deployment 2/2 Ready after measurement rollback; PostgreSQL Deployment 1/1 Ready; `/health` returned HTTP 200 with database connected. Scaling from 2 to 4 reached 4/4 Ready in 7.988 seconds and was restored to 2/2. Existing K8S-07/K8S-10/K8S-11/K8S-12 evidence remains the detailed self-healing, PVC persistence, database alignment and integration record.
- **Receiver decision:** Pending — Amr must review the manifest/image/runtime handoff and record Accepted / Rejected / Accepted with issues.
- **Integration decision:** Pending — Integration & Measurement Lead must verify the stage evidence and record the independent decision.
- **Next action:** Review `evidence/stage-3-kubernetes/`, confirm the exact deployed image and runtime configuration, then record each receiver decision. No acceptance is assumed or fabricated.


## Stage 4 — Hybrid current Linux deployment and verification (2026-12-20)

- **Stage:** Stage 4 — Hybrid deployment.
- **Sender / role:** Team Lead / integration verification.
- **Receiver / role:** Integration & Measurement Lead and Kubernetes Engineer.
- **Source implementation:** `C:\Users\mahmo\Downloads\New folder (4)`; source resource names and topology retained in `deployment/hybrid/`.
- **Current Linux runtime:** VM PostgreSQL 18.6 at `192.168.73.128`; Minikube namespace `securelearn-hybrid`; Deployment `securelearn-web` 2/2 Ready using `securelearn-web:stage2`; Service `securelearn-web-svc` NodePort 31603.
- **Security/configuration:** `securelearn-secrets` was created from the VM application's protected environment. Secret values are not in Git or evidence. Deployment explicitly constructs `DATABASE_URL` and starts Gunicorn directly because the VM's legacy migration ledger has 14 rows but no checksum column and is owned by `postgres`; the app role cannot run the image's startup `ALTER TABLE`.
- **Tests:** TCP and authenticated SQL to VM PostgreSQL passed from both Pods; `/health` HTTP 200; `/` 200, `/login` 200, `/quiz` 302 as expected. Both Pods deleted and recreated; same existing quiz result ID 2 retrieved after replacement; DB row count remained 2. Scale 2→4 reached four Ready replicas in 12.527 seconds and returned to two. Stage 3 remains 2/2 Flask and 1/1 PostgreSQL.
- **Evidence:** `evidence/stage-4-hybrid/HYB-06-current-linux-validation-2026-12-20.md`; original source evidence HYB-01 through HYB-05 remains unchanged.
- **Open items:** No new quiz result was submitted in the current-Linux Pod recreation test. Receiver/owner acceptance remains pending. Windows project sync and repository publication are in progress.
- **Receiver decision:** Pending.
- **Date:** 2026-12-20.
- **Next owner / action:** Integration & Measurement Lead to review HYB-06, run a new quiz submission and verify its result after Pod recreation, then record acceptance.


## Stage 4 — new quiz persistence verification (2026-12-21)

- **Stage:** Stage 4 — Hybrid deployment.
- **Sender / role:** Integration verification / Team Lead.
- **Receiver / role:** Integration & Measurement Lead and Kubernetes Engineer.
- **Test:** Submitted a new Mobile Security quiz. The application showed attempt #3 with score 33/100. The VM PostgreSQL database returned result ID 3 with status submitted.
- **Pod recreation:** Both Stage 4 Pods were deleted. The Deployment rollout completed successfully and replacement Pods securelearn-web-859b6d48d9-c4wvb and securelearn-web-859b6d48d9-k8dch both reached 1/1 Running.
- **Persistence result:** PostgreSQL result ID 3 remained retrievable after both application Pods were recreated.
- **Evidence:** evidence/stage-4-hybrid/HYB-07-quiz-persistence-after-pod-recreation-2026-12-21.md. Token values are intentionally excluded.
- **Technical result:** Tested — Passed.
- **Receiver decision:** Pending; no receiver approval is inferred from the successful test.
- **Date:** 2026-12-21.
- **Next owner / action:** Complete the remaining comparison measurements and final submission artifacts; obtain the actual reviewer/receiver decision when reviewed.
