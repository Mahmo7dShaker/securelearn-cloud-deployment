# CHANGES — Dynamic Quiz Management Platform

Enhancement of the existing SecureLearn Flask application. Nothing was rebuilt and no
existing content, design, route or result snapshot was replaced.

## 1. Apply it

1. Run the SQL (additive, safe to re-run, works on a live database):

   ```bash
   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_dynamic_quiz.sql
   ```

   The same statements are already appended to `database/schema.sql`, so a fresh
   install from `schema.sql` + `seed.sql` needs nothing extra.

2. Sign in with an account. `migration_users.sql` (and `seed.sql` for a fresh install)
   creates `admin` / `Admin-Demo-2026!` and `student` / `Student-Demo-2026!`. **Change both
   passwords** with "My password" in the navigation or
   `ACCOUNT_PASSWORD='...' python scripts/create_user.py --username admin --reset`.
   `ADMIN_PIN` is gone; there is no shared secret to set.

3. Start the app as before (`flask --app app run`, `gunicorn app:app`, or Docker).
   `/admin` is linked from the site footer.

## 2. SQL to run

Twelve additive migrations, in this order:

```bash
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_dynamic_quiz.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_quizzes_backups.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_question_bank.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_users.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_question_types.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_more_types.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_exam_modes.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_activity_analytics.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_feedback.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_version_history.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_quiz_display_rules.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_attempt_lifecycle.sql
```

Or let the runner do it, in the same order and only once each:

```bash
DATABASE_URL=... python scripts/migrate.py
DATABASE_URL=... python scripts/migrate.py --status
```

`migration_dynamic_quiz.sql` adds the admin columns and settings table.
`migration_quizzes_backups.sql` adds the quiz tables and the backup table and seeds one
published quiz per category. `migration_question_bank.sql` adds question difficulty, points,
topic and the tag tables. `migration_users.sql` adds accounts, ties attempts to an account and
a quiz, and marks quizzes public or private. The remaining eight add multi-answer and text
question types, exam rules, the activity log, feedback and notifications, question version
history, the per-quiz review policy, and the attempt lifecycle. All twelve are idempotent. The statements are also in `schema.sql`
(tables) and `seed.sql` (seeding), so a fresh install needs nothing extra.


```sql
CREATE TABLE IF NOT EXISTS awareness_modules (
    id INTEGER PRIMARY KEY,
    title VARCHAR(180) NOT NULL,
    category VARCHAR(80) NOT NULL,
    summary TEXT NOT NULL,
    content_json JSONB NOT NULL
);

ALTER TABLE categories ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE awareness_modules ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;

CREATE TABLE IF NOT EXISTS app_settings (
    key VARCHAR(60) PRIMARY KEY,
    value JSONB NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO app_settings (key, value) VALUES ('quiz_questions_per_quiz', '10'::jsonb)
ON CONFLICT (key) DO NOTHING;

CREATE INDEX IF NOT EXISTS idx_categories_active ON categories(is_active);
CREATE INDEX IF NOT EXISTS idx_awareness_modules_active ON awareness_modules(is_active);
```

No existing table is dropped, no column is altered or retyped, no row is deleted or
rewritten, and `quiz_results` / `result_answers` are untouched.

## 3. Files added

| File | What it does |
| --- | --- |
| `database/migration_dynamic_quiz.sql` | The additive migration above, with usage notes. |
| `app/admin_content.py` | Pure validation for category, question, module and import payloads (no database access, unit-testable). |
| `app/settings.py` | Reads/writes the `app_settings` quiz settings with defaults and clamping. |
| `app/routes/admin.py` | The `/admin` blueprint: PIN sign-in, dashboard, categories, questions, academy modules, quiz settings, import/export. |
| `app/templates/admin_base.html` | Admin shell extending the existing `base.html` (adds the admin sub-navigation and sign-out). |
| `app/templates/admin_login.html` | PIN form / "admin disabled" page. |
| `app/templates/admin_dashboard.html` | Content counts and shortcuts. |
| `app/templates/admin_questions.html` | Question list with search, status and category filters, plus edit/disable/delete actions. |
| `app/templates/admin_question_form.html` | Create/edit form: category, type, question, scenario context, 2–8 options with the correct one marked, explanation, active flag. |
| `app/templates/admin_categories.html` | Add a category, plus one collapsible editor per category. |
| `app/templates/admin_modules.html` | Academy module list with edit and enable/disable. |
| `app/templates/admin_module_form.html` | Create/edit an academy module (title, topic, summary, what/why, warning signs, safe practices, what to do, active flag). |
| `app/templates/admin_settings.html` | Questions per quiz. |
| `app/templates/admin_content.html` | JSON import (file or paste) and export. |
| `tests/test_admin.py` | 48 tests for the admin area that need no PostgreSQL. |
| `tests/admin_integration.py` | Live-PostgreSQL end-to-end check of the admin area in a disposable schema. |
| `IMPLEMENTATION_REPORT.md` | The pre-development audit section 2 of the specification asks for: architecture, where quiz data lives, what must stay unchanged, files changed vs untouched, compatibility issues, chosen approach. |
| `DELIVERY_REPORT.md` | Answer to section 27 of the specification: completed features, created and modified files, migration process, content-preservation evidence, test results, known limitations, admin usage, backup instructions, future backend notes. |
| `database/migration_quizzes_backups.sql` | Quizzes, quiz membership and content backups. |
| `database/migration_question_bank.sql` | Question difficulty, points, topic and the `tags` / `question_tags` tables. |
| `database/migration_users.sql` | Accounts, attempt ownership, quiz visibility and the two seeded demo accounts. |
| `app/auth.py` | Password hashing, `authenticate()` with a database-backed lockout, sign-in/out, and the `login_required` / `participant_required` / `admin_required` decorators. |
| `app/routes/auth_routes.py` | `/login`, `/logout` and `/account/password`. |
| `app/routes/admin_users.py` | `/admin/users`: create, replace a password, enable and disable accounts. |
| `app/templates/auth_login.html`, `auth_password.html`, `admin_users.html`, `forbidden.html` | Sign-in, own-password, account list and 403 pages. |
| `scripts/create_user.py` | Management command to create or reset an account without the UI. |
| `tests/test_auth.py` | Account tests that need no database: hashing, policy, every sign-in outcome, lockout, sessions, password change, role gating. |
| `app/quizzes.py` | Quiz validation, question selection (count, random, shuffle), export shape. |
| `app/backup.py` | Backup payload build/validate/restore, retention, diff preview. |
| `app/routes/admin_quizzes.py` | `/admin/quizzes`: CRUD, statuses, duplicate, membership, per-quiz export. |
| `app/routes/admin_backups.py` | `/admin/backups`: create, list, download, restore, delete. |
| `app/templates/admin_quizzes.html` | Quiz list with search, filter, sort and status actions. |
| `app/templates/admin_quiz_form.html` | Quiz settings form. |
| `app/templates/admin_quiz_questions.html` | Question membership, ordering and add/remove. |
| `app/templates/admin_backups.html` | Backup list, create, restore preview. |
| `app/templates/admin_import_preview.html` | Two-step import: what the file would change. |
| `tests/test_quizzes.py` | Quiz selection and backup validation tests (no database). |
| `tests/test_question_bank.py` | Tag parsing, question metadata validation, weighted scoring and backup metadata tests (no database). |
| `INCREMENTS.md` | One report per delivered increment. |
| `CONFORMANCE.md` | Every specification section with its status, evidence and what a PARTIAL still needs. |
| `CHANGES.md` | This file. |

## 4. Files modified

| File | Change |
| --- | --- |
| `app/__init__.py` | Reads `ADMIN_PIN` into the app config and registers the admin blueprint. |
| `app/routes/main.py` | Quiz size comes from `app_settings` (default 10, clamped 1–10); the home page, quiz picker and Academy list only show enabled categories and active modules; the quiz page shows the configured question count. |
| `app/templates/base.html` | Footer link to `/admin`. |
| `app/templates/index.html` | Topic count is now derived from the categories actually shown instead of the hard-coded word "ten". |
| `app/templates/quiz.html` | "up to N questions" uses the configured limit instead of the hard-coded 10. |
| `app/static/style.css` | Admin block appended: sub-navigation, forms, tables, collapsible category editors, success flash. Same palette, same font stack, no framework. |
| `database/schema.sql` | The migration statements appended, so a fresh database includes them. |
| `.env.example` | Documents `ADMIN_PIN`. |
| `app/__init__.py` | Registers the quiz and backup blueprints. |
| `app/routes/main.py` | The quiz route reads quizzes (status, membership, count, random, shuffle) instead of categories. |
| `app/routes/admin.py` | Import became preview + apply; a question created inside a quiz joins it. Question bank: difficulty/points/topic/tags on create, edit and duplicate, tag writes, difficulty and tag filters, usage counts. |
| `app/admin_content.py` | Validates difficulty, points (1–100), topic and up to 10 tags; `parse_tags` normalises the comma-separated field. |
| `app/scoring.py` | `calculate_points_score` for weighted percentages; `calculate_score` kept for callers that count questions. |
| `app/routes/main.py` | The submit path grades by points and stores the weighted percentage; the snapshot carries each question's points. |
| `app/backup.py` | Backup and restore carry difficulty, points, topic and tags. |
| `app/quizzes.py` | Quiz snapshot and export carry question points and difficulty. |
| `app/templates/admin_questions.html` | The question bank: text/status/category/difficulty/tag filters, level and "Used in" columns, duplicate action. |
| `app/__init__.py` | Registers the account blueprints, loads the signed-in user on every request and exposes `current_user` to templates. `ADMIN_PIN` removed from the config. |
| `app/routes/admin.py` | Every route now requires the administrator role through `app.auth`; the old PIN gate, the PIN page and the "admin disabled" page are gone, `/admin/login` redirects to `/login`. |
| `app/routes/main.py` | Private quizzes ask anonymous visitors to sign in, attempts store `user_id` and `quiz_id`, a result page opens only for its owner (or an administrator), and `/history` is per account. |
| `app/quizzes.py` | Quiz lookups return `is_public`. |
| `app/templates/base.html` | Shows the signed-in username with Sign out, or a Sign in link. |
| `app/templates/admin_base.html` | Accounts and My password links, and the demo-password warning. |
| `app/templates/history.html` | Per-account history with the quiz title; administrators see every attempt. |
| `.env.example` | `ADMIN_PIN` replaced by a note on the database accounts and the two demo passwords that must be changed. |
| `tests/test_admin.py` | Signs in with an administrator account instead of a PIN, and covers the role checks. |
| `tests/test_application_integrity.py` | Expects the new attempt INSERT columns. |
| `tests/integration_smoke.py`, `tests/admin_integration.py` | Sign in with real accounts; the admin script also proves role gating, account creation, disabling, ownership of results and the last-administrator guard. |
| `app/templates/admin_question_form.html` | Difficulty, points, topic and tags fields plus the shared-question notice. |
| `app/static/style.css` | Column width for the level column. |
| `app/templates/quiz.html` | Lists published quizzes; shows the selected quiz's title. |
| `app/templates/admin_base.html` | Navigation gains Quizzes and Backups. |
| `app/templates/admin_settings.html` | The questions-per-quiz setting is now the default for new quizzes. |
| `app/templates/admin_content.html` | Import explains the two-step flow. |
| `database/seed.sql` | Seeds one published quiz per category with active questions. |

## 5. Behaviour notes

- **Delete is guarded.** A question used by a saved attempt cannot be deleted (its
  `result_answers` rows would break); the admin area refuses and suggests disabling it
  instead. Unused questions can be deleted.
- **Export matches the reference file.** The default export is the active question bank in
  the `content/quiz_questions.json` shape; exporting the reference database reproduces that
  file field for field. `?all=1` adds disabled questions for a full backup.
- **Import never deletes.** Records with an existing `id`, or the same category and
  question text, are updated; everything else is added. Re-importing the same file
  updates and adds nothing. Import does not change the active flag of existing rows.
- **Import limits.** Up to 500 questions and 512 KB per import (the app-wide 64 KB form
  limit is raised for this one endpoint only).
- **Scenario context is optional.** The shipped `content/quiz_questions.json` has
  scenario questions with `scenario_context: null`, so the validator accepts it.
- **Categories.** A category shows on the home page and in the quiz picker only while
  it is enabled *and* has at least one active question (unchanged join, plus `is_active`).
- **Security.** PIN compared in constant time, 5 failed attempts lock the session for
  5 minutes, the form token rotates on sign-in, every admin POST requires CSRF, admin
  responses are `Cache-Control: no-store` and `X-Robots-Tag: noindex`, and `next`
  redirects are restricted to `/admin…` paths.
- **Questions are shared, not copied.** A question lives in the bank and can sit in several
  quizzes. Editing it changes every quiz that uses it; the edit form says how many, and
  Duplicate makes an independent copy (marked " (copy)") to change one quiz only.
- **Points are weighted.** Each question earns its `points` value when answered correctly and
  the percentage is earned points over total points. Every question at 1 point gives exactly
  the old per-question percentage, so existing results keep their numbers. Question count
  (`correct_answers` / `total_questions`) is still stored separately for the review page.
- **Accounts replace the PIN.** A person signs in at `/login`; the session carries only the
  account id and every request reloads the account, so disabling an account or changing a role
  applies immediately. Five wrong passwords lock that account for five minutes (stored in the
  database, not the session). Passwords are werkzeug hashes; the plain value is never stored.
- **Quizzes are public or private.** A public quiz can be taken without signing in (the
  migration marks every pre-existing quiz public so old links keep working). A private quiz
  asks anonymous visitors to sign in. New quizzes are private unless the administrator says
  otherwise.
- **Attempts belong to an account.** A signed-in attempt stores `user_id` and `quiz_id` and
  shows in that student's `/history`. A result page opens for its owner, for an administrator,
  or for anyone when the attempt is anonymous. Anonymous attempts stay possible on public
  quizzes and are labelled "Anonymous".
- **Eight question types.** Knowledge check, scenario, true/false, multi-select, fill-in, short
  answer, matching and ordering. Each one is validated on the server, graded on the server and
  reviewed in words on the result page.
- **Exam rules are per quiz.** Time limit, pass mark, attempt limit and an availability window.
  A late submission is refused and not saved; a pass mark records pass/fail on the attempt.
- **The review policy is per quiz and stored on the attempt.** Practice or exam mode, retakes,
  correct answers, explanations and the answer review page can each be turned off; the learner
  sees the score only, while an administrator still sees the full review.
- **Activity log and analytics.** Every content and account change is logged and listed at
  `/admin/activity`. `/admin/analytics` shows attempts, averages, pass rates, the last 14 days
  and a leaderboard that ranks real accounts only.
- **Feedback and notifications.** Learners can report a problem with a question from the answer
  review; administrators get an in-app notification, a queue and a resolve action.
- **Version history.** Each question edit stores the previous state; an administrator can list
  the versions and restore one, and a restore keeps the state it replaced.
- **Unchanged.** Signed four-hour question snapshots, answer validation, `/dashboard` redirect
  and the health endpoint.

## 6. Tests

| Command | Needs a database | Result |
| --- | --- | --- |
| `python -m unittest discover -s tests -p "test_*.py"` | No | 139 tests, all pass (14 pre-existing + 125 new) |
| `python tests/integration_smoke.py` | Yes (`DATABASE_URL`) | passes unchanged |
| `python tests/validate_seed.py` | Yes (`SEED_TEST_DATABASE_URL`) | passes; 8 categories / 12 questions / idempotent |
| `python tests/admin_integration.py` | Yes (`DATABASE_URL`) | passes; drives every admin flow end to end |
| `python tests/smoke_test.py http://127.0.0.1:5000` | Yes (running app) | passes |
| `python tests/migration_check.py` | Yes (`DATABASE_URL`) | passes; twelve migrations in dependency order, legacy and fresh, twice |
| `python tests/content_import_check.py` | Yes (`DATABASE_URL`) | passes; every published quiz has active questions after the import |

The unit suite needs no PostgreSQL: the admin tests replace the connection with a
scripted cursor. Only the three scripts in the second half of the table need a live
database.

## 7. Audit round (post-delivery)

The delivered application was audited and the findings fixed in place. `AUDIT_PHASE2_REPORT.md`
lists every finding with the file, line and regression test. Summary:

- **Migrations** run in dependency order through `scripts/migrate.py`, with a `schema_migrations`
  ledger, on both a legacy and a fresh database.
- **Shuffled answers** keep their correctness for single answer, multi-select, true/false,
  ordering and matching questions.
- **Checkboxes** (shuffle, random selection, allow retakes, the review flags, `is_public`, a
  question's `is_active`, multi-select answers) are read with `getlist`, so a checked box stores
  true.
- **Backups** carry every answer field and every quiz setting; restores validate types and
  ranges and never blank an advanced field from an older payload.
- **Attempts** are single-submission (unique `attempt_token`), respect `allow_retakes` and
  `max_attempts`, and check ownership and quiz status inside the submit transaction.
- **Anonymous results** are reachable only through their unguessable access link.
- **A fresh install** following the README now ends with every published quiz serving questions.
- **New files**: `scripts/migrate.py`, `database/migration_attempt_lifecycle.sql`,
  `tests/migration_check.py`, `tests/content_import_check.py`, `tests/test_quiz_settings.py`,
  `AUDIT_PHASE2_REPORT.md`.
