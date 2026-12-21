# Deployment Readiness Review

**Review date:** 2026-12-21

**Review basis:** Current application source, automated quality checks, Docker Compose configuration, Kubernetes manifests, and dated Minikube runtime evidence.

**Decision:** The application test suite and Stage 2 Docker acceptance are recorded as passed. Stage 3 Kubernetes is deployed and runtime-tested, including PostgreSQL 17.12 alignment and persistence verification. Stage 1 VM service operation and Stage 4 Hybrid integration have since been rechecked; Stage 4 new-quiz persistence after both-Pod recreation is documented in HYB-07. Formal receiver/reviewer sign-offs and final submission artifacts remain separate.

## Application quality

- Windows and Linux test suites: 151 passed in each environment.
- Ruff lint and format checks passed in both environments.
- Python compilation and Git whitespace checks passed.
- Admin/role, learning progress, quiz, results, notifications, content import, and migration workflows passed automated integration checks against a disposable database. The final browser visual check remains pending.
- The stylesheet endpoint returns HTTP 200 with the expected CSS content type. The previously observed unstyled browser view still requires visual confirmation after a hard refresh.

## Deployment status

| Stage | Verified state | Remaining work |
|---|---|---|
| Stage 1 — VM | Ubuntu VM, Nginx, systemd/Gunicorn and PostgreSQL are active; host-side and DB-connected health checks passed. | Record full VM reboot and clean-runbook reproduction; obtain actual reviewer decision. |
| Stage 2 — Docker | Accepted in the dated Stage 2 record. Compose declares PostgreSQL 17.12. | Revalidate only if the Docker deployment configuration or application image changes after the accepted baseline. |
| Stage 3 — Kubernetes | Minikube runtime verified. Flask 2/2 Ready; PostgreSQL 17.12 1/1 Ready; health, migration ledger, scaling, self-healing, and PVC persistence verified. | Record final owner/integration-lead acceptance and complete the final browser/user walkthrough. Evidence is under `evidence/stage-3-kubernetes/`. |
| Stage 4 — Hybrid | Deployed; both Pods connect to VM PostgreSQL. New quiz result ID 3 survived deletion and recreation of both Pods (HYB-07). | Complete comparison measurements and record actual reviewer/receiver decision. |

## Database alignment

Docker Compose and Kubernetes now use `postgres:17-alpine`. The existing PostgreSQL 16.16 Kubernetes data was backed up and restored into PostgreSQL 17.12. The migration ledger and existing user/quiz data counts were verified. The previous PostgreSQL PVC remains available as a rollback copy until final release review.

## Acceptance decision

- Application automated checks: **Passed**.
- Stage 2 Docker: **Accepted** by its dated acceptance record.
- Stage 3 Kubernetes runtime checks and shared-manifest criterion K8S-09: **Passed**; final owner/integration-lead acceptance remains separate.
- Stage 1 VM: **Runtime tested**; reboot/reproducibility evidence and reviewer decision remain open.
- Stage 4 Hybrid: **Runtime tested**; new-quiz persistence after both-Pod recreation passed; formal reviewer decision remains open.
- Full manual WCAG 2.2 AA, screen-reader acceptance, and independent penetration testing: **Not claimed**.

Do not mark the entire project Accepted until the remaining required stage and owner/reviewer gates are satisfied.


## Four-model measurement follow-up — 2026-12-21

- Docker Compose started four application replicas against an isolated disposable PostgreSQL database; all four health checks passed in 25.735 seconds. The temporary project, network, containers, and volume were removed.
- Stage 3 Kubernetes scaled from two to four Ready replicas in 19.283 seconds and was restored to two.
- Stage 4 Hybrid scaled from two to four Ready replicas in 13.005 seconds and was restored to two. A separate scale-to-zero test returned HTTP 000; recovery to two Ready Pods took 12.812 seconds and restored HTTP 200/database connectivity. Result ID 3 remained stored.
- VM systemd Stop/Start-to-healthy was measured once at 0.860 s; a temporary four-worker Gunicorn launch reached first healthy response in 0.066 s using the protected service environment. Four independent VM application copies/operator effort and full VM reboot remain unmeasured. See evidence/measurements/MEAS-2026-12-21-vm-controlled-follow-up.md.
- These values use different start conditions; they are operational observations, not an apples-to-apples benchmark. See evidence/measurements/MEAS-2026-12-21-four-model-runtime-snapshot.md.
