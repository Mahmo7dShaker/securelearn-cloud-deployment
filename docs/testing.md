# Testing Strategy and Verified Results

## Purpose

Use the same functional scenarios across deployment models where technically applicable. Keep developer-local, database integration, and deployment acceptance evidence separate.

## Application checks

- Health endpoint responds and reports PostgreSQL connectivity.
- Landing page, Academy, module details, quiz topic selection, category quiz, result review, and history routes behave as expected.
- Missing, invalid, duplicate, unexpected, and tampered answer submissions are rejected.
- A valid attempt is scored server-side as an integer percentage out of 100.
- Correct/incorrect feedback includes the submitted answer, correct answer, and explanation.
- Result summary reports total, correct, incorrect, and percentage score.
- Attempt is persisted and can be retrieved from the result URL and history page.
- CSRF token and signed, expiring quiz snapshot are required for submission.

## Current verified application results

The current recorded verification is in ../TEST_RESULTS.md and application-handoff.md.

Recorded results:
- Unit and application-integrity tests: 12/12 passed (6 integrity + 6 scoring tests).
- PostgreSQL integration smoke against a disposable test database: passed.
- Schema/seed compatibility validation against a disposable test database: passed.
- Content importer: 15 modules, 32 active questions, 10 categories, 14 scenario-style questions.
- Python compilation, Academy JavaScript syntax, and git diff --check: passed.
- Responsive checks: no horizontal overflow at the tested 320–430px, 640px, 768px, 1024px, and 1280px viewports.
- Keyboard checks passed for the documented navigation and quiz-answer paths; keyboard activation of quiz submission is not claimed.
- axe-core 4.10.3: zero violations and zero incomplete items across seven routes at 390px and 1280px.

These are recorded developer-workstation and disposable-database results. They do not establish VM, Docker, Kubernetes, or Hybrid deployment acceptance.

## Historical evidence

evidence/stage-1-vm/application-local-smoke-test.md records an earlier workstation smoke test with the initial 8-category/12-question seed. It is historical and superseded by the current 10-category/32-question application verification. Do not use its counts as current application state.

## Repeatable commands

```bash
python -m unittest discover -s tests -v
python -m compileall -q app scripts tests
node --check app/static/academy.js
git diff --check
```

The HTTP smoke test requires a running application and a reachable PostgreSQL database:

```bash
python tests/smoke_test.py http://127.0.0.1:5000
```

For a fresh-install and seed-idempotence check, set SEED_TEST_DATABASE_URL to a dedicated disposable PostgreSQL database and run:

```bash
python tests/validate_seed.py
```

The script creates a uniquely named temporary schema, runs schema/seed validation twice, checks the question bank, and drops only that temporary schema. Inspect the script before execution and never point it at a primary database.

The integration smoke test also requires an explicitly configured disposable test database:

```bash
python tests/integration_smoke.py
```

## Deployment acceptance

- Stage 1: Ubuntu VM boots; PostgreSQL and Nginx are active; Flask connects to PostgreSQL; host browser reaches the application through Nginx on the VM IP; attempts persist; service and VM restart behavior is verified.
- Stage 2: application and database run as separate containers on one Docker network; database data survives container recreation.
- Stage 3: application runs with two replicas behind a Service; a deleted Pod is replaced; scaling from two to four replicas is demonstrated.
- Stage 4: Kubernetes-hosted application reads/writes to the Stage 1 VM database; data remains after application Pods are deleted/recreated.

Save actual commands, expected/actual results, screenshots, and logs under the matching evidence/stage-* directory. Do not mark a test passed without inspecting its output.

## Open verification

- Full manual WCAG 2.2 AA review and verified screen-reader acceptance remain open.
- Ubuntu VM/Nginx deployment acceptance remains open.
- Docker, Kubernetes, and Hybrid deployment acceptance remain open.
- Independent penetration testing has not been performed.
