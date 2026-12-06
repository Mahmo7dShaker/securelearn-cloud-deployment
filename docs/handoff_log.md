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
