# Testing and Quality Checks

## Automated code checks

Install development dependencies with python -m pip install -r requirements-dev.txt, then run from the repository root:

~~~powershell
python -m ruff check app scripts tests
python -m ruff format --check app scripts tests
python -m compileall -q app scripts tests
python -m unittest discover -s tests -q
~~~

The unit suite runs without a live PostgreSQL server. Database-dependent error logs from tests that deliberately simulate an unavailable database are expected; the suite must still finish with an OK result.

## Database integration checks

The following scripts create uniquely named temporary schemas, apply the project schema and required migrations, exercise the application, and remove their schemas in a finally block:

- tests/admin_integration.py — authentication, roles, administration, content management, quiz settings, feedback, backups, and restore behaviour.
- tests/lms_progress_integration.py — lesson completion, failed and passed quiz attempts, and course progress.
- tests/content_import_check.py — content import and idempotency.
- tests/migration_check.py — migration ordering and upgrade behaviour.

Set DATABASE_URL to a disposable PostgreSQL database before running these scripts. Never point integration tests at the primary project database or production.

Example:

~~~powershell
$env:DATABASE_URL = "postgresql://user:password@localhost:5432/securelearn_test"
python tests/admin_integration.py
python tests/lms_progress_integration.py
python tests/content_import_check.py
python tests/migration_check.py
Remove-Item Env:DATABASE_URL
~~~

## Functional checks

- Health endpoint returns HTTP 200 and confirms database connectivity.
- Guests are redirected away from learner and quiz content.
- Students can open courses and lessons.
- Lesson completion is stored per learner.
- Published quizzes load only active questions.
- Invalid, stale, duplicate, and unauthorized quiz submissions are rejected.
- Valid attempts store the score and answer snapshots.
- Failed attempts remain in history but do not complete a quiz.
- A passed quiz contributes to course progress once.
- A learner sees only their own result history.

## Deployment checks

- **Stage 1 — VM:** open the application through Nginx from the host browser; verify Flask-to-PostgreSQL connectivity and service restart behaviour.
- **Stage 2 — Docker:** verify the app and database run as separate containers, the health check succeeds, and PostgreSQL data survives container restart.
- **Stage 3 — Kubernetes:** verify the two-replica Flask Deployment and Service, Pod self-healing, and scaling from two to four replicas.
- **Stage 4 — Hybrid:** verify the Kubernetes application connects to PostgreSQL on the Stage 1 VM and data remains available after application Pods are recreated.

Store exact commands, source revision, environment, expected and actual results, and screenshots/logs under the matching evidence/stage-* directory. Do not treat a manifest or a successful image build as deployment acceptance.
