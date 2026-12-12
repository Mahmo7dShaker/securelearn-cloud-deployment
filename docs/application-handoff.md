# Application Handoff

## Application

SecureLearn is a Flask-based learning management system backed by PostgreSQL. The application uses server-rendered Jinja templates, CSS, and vanilla JavaScript.

- Application factory: `app:create_app()`.
- Runtime: Gunicorn on port `5000`.
- Configuration: `DATABASE_URL`, `SECRET_KEY`, and `APP_ENV`.
- Database setup: base schema and seed SQL, followed by the ordered migrations in `database/`.

## Delivered functionality

- Course catalogue and course details.
- Lessons with manual completion tracking.
- Published quizzes with configurable passing scores.
- Saved quiz attempts, answer snapshots, and result review.
- Course progress based on completed lessons and passed quizzes.
- Administrative course, lesson, quiz, question-bank, and user management.
- Activity, feedback, notifications, analytics, and content backups.
- CSRF validation, signed quiz snapshots, server-side answer validation, parameterized SQL, and health checks.

## Main routes

- `GET /` — public landing page.
- `GET /my-learning` — signed-in learner catalogue and progress.
- `GET /courses/<id>` — course contents and progress.
- `GET /academy/<id>` — lesson content.
- `POST /academy/<id>/complete` — record lesson completion.
- `GET /quiz?category=<slug>` — load a published quiz.
- `POST /submit` — validate, score, and save an attempt.
- `GET /results/<id>` — saved result review.
- `GET /history` — signed-in learner's saved attempts.
- `GET /health` — application and database health.

Legacy `/academy` and `/courses` catalogue URLs redirect to the current learner experience.

## Database and content

Use `scripts/migrate.py` to apply pending migrations. The content importer is `scripts/import_awareness_content.py`. Verify the target database before running setup or import scripts. Use a disposable PostgreSQL database for integration and migration tests.

## Local checks

```powershell
python -m compileall -q app scripts tests
python -m unittest discover -s tests -q
```

The admin and LMS progress integration scripts require a disposable PostgreSQL database. They must not be run against production or the primary project database.

## Deployment boundary

The Docker deployment configuration is maintained at `deployment/docker/compose.yaml`. VM, Kubernetes, and hybrid files are deployment assets; their presence does not establish current deployment acceptance. Consult the dated evidence under `evidence/` and verify the target environment before making operational claims.

## Security

Keep `.env`, database dumps, passwords, tokens, and private connection strings outside source control. Replace seeded demo passwords before exposing the application.
