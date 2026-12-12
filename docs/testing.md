# Testing Strategy

Use the same functional test cases across deployment models.

## Application checks

- Health endpoint responds and reports PostgreSQL connected.
- Landing page lists categories backed by PostgreSQL.
- Quiz page loads MCQ and short scenario-based questions.
- Missing, invalid, and tampered answer submissions are rejected.
- A valid attempt is scored as an integer percentage out of 100.
- Correct/incorrect feedback includes submitted answer, correct answer and explanation.
- Result summary reports total, correct, incorrect and percentage score.
- Attempt is persisted and can be retrieved from the result URL and history page.
- CSRF token is required on quiz submission.

## Developer workstation checks already run

The application was tested against the local PostgreSQL 19 database. The schema and seed scripts produced 8 categories and 11 synthetic questions; health, home, quiz, history, submission and stored result retrieval returned successful responses. See [../evidence/stage-1-vm/application-local-smoke-test.md](../evidence/stage-1-vm/application-local-smoke-test.md).

These local tests do not prove VM deployment acceptance.

## Repeatable commands

```bash
python -m unittest discover -s tests -v
python tests/smoke_test.py http://127.0.0.1:5000
```

The HTTP smoke test requires a running app and a reachable PostgreSQL database. Do not treat a skipped/unavailable HTTP endpoint as a pass.

To validate a fresh install and seed idempotence, set `SEED_TEST_DATABASE_URL` to a dedicated disposable PostgreSQL database and run `python tests/validate_seed.py`. The script creates a uniquely named temporary schema, runs schema/seed twice, checks the question bank, and drops only that temporary schema.

## Deployment acceptance

- Stage 1: Ubuntu VM boots; PostgreSQL and Nginx are active; Flask connects to local PostgreSQL; host browser reaches the application through Nginx on the VM IP; attempts persist; service/VM restart works.
- Stage 2: app and database are separate containers on the same Docker network; data survives container restart.
- Stage 3: two replicas behind a Service; deleted Pod is replaced; scale from two to four.
- Stage 4: Kubernetes app reads/writes to Stage 1 VM database; data remains after app Pods are deleted/recreated.

Save real commands, expected/actual results, screenshots and logs under the matching `evidence/stage-*/` directory.
