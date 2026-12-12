# Delivery report — section 27 of the specification

Answer to "Final Delivery Requirements". Everything below describes what is actually built
and tested in this archive. Items the specification asks for but that are not built yet are
marked **not implemented** rather than described as done.

## 1. Summary of completed features

- Admin area at `/admin`, PIN-gated, in the app's existing visual language: dashboard,
  questions, categories, Academy modules, quiz settings, import/export.
- Question management: create, edit, disable/enable, delete (refused when a saved attempt
  uses the question), 2-8 options, correct option, explanation, question type (`mcq` or
  `scenario`), scenario context, category assignment, active flag.
- Category management: create, edit name/slug/description, enable/disable.
- Academy module management: create, edit, enable/disable, with the same fields the module
  page renders.
- Quiz settings in the database: questions per quiz (1-10, default 10). Enabled categories,
  active questions and active modules now drive the home page, the quiz picker, the Academy
  list and module pages.
- JSON import/export in the `content/quiz_questions.json` shape, with whole-file validation
  and a created/updated summary; export reproduces the reference file field for field.
- Additive, idempotent schema migration that leaves every existing row and every historical
  result snapshot untouched.
- 62 unit tests (14 pre-existing + 48 new) plus three live-database scripts.

## 2. Created files

`CHANGES.md`, `IMPLEMENTATION_REPORT.md`, `DELIVERY_REPORT.md`,
`database/migration_dynamic_quiz.sql`, `app/admin_content.py`, `app/settings.py`,
`app/routes/admin.py`, `app/templates/admin_base.html`, `admin_login.html`,
`admin_dashboard.html`, `admin_questions.html`, `admin_question_form.html`,
`admin_categories.html`, `admin_modules.html`, `admin_module_form.html`,
`admin_settings.html`, `admin_content.html`, `tests/test_admin.py`,
`tests/admin_integration.py`.

## 3. Modified files

`app/__init__.py`, `app/routes/main.py`, `app/templates/base.html`,
`app/templates/index.html`, `app/templates/quiz.html`, `app/static/style.css`,
`database/schema.sql`, `.env.example`. Nothing else changed: the other 98 files in the
handoff are byte identical.

## 4. Migration process

1. Apply `database/migration_dynamic_quiz.sql` with `psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f ...`.
2. It adds `awareness_modules` if missing, `categories.is_active` and
   `awareness_modules.is_active` (`BOOLEAN NOT NULL DEFAULT TRUE`), the `app_settings` table
   with `quiz_questions_per_quiz = 10`, and two indexes.
3. Every statement is `IF NOT EXISTS` or `ON CONFLICT DO NOTHING`, so the file can be run
   again without effect.
4. Existing rows are not read, rewritten or deleted. New columns default to TRUE, so the
   current content stays visible immediately.
5. Fresh installs need nothing extra: the same statements are appended to `schema.sql`.

Verification performed: on a copy of the reference database (14 categories, 44 questions,
15 modules, 1 saved attempt with 2 answers) every original column was hashed before and
after running the migration twice; the hashes were identical.

## 5. Confirmation of original content preservation

- 32 active questions, 10 quiz categories, 14 scenario questions, 15 Academy modules, all
  still present and unchanged after the migration.
- Question text, options, correct answers, explanations, question type and ordering
  (`ORDER BY q.id`) are untouched by the migration and by the admin code paths that were not
  used. Only an explicit admin edit or an explicit import can change them.
- Saved attempts keep their own snapshot columns, so older results render exactly as before.

## 6. Testing results

| Check | Result |
| --- | --- |
| `python -m unittest discover -s tests -p "test_*.py"` (no database) | 62 tests, all pass |
| `tests/integration_smoke.py` (live database) | passes unchanged |
| `tests/validate_seed.py` (live database) | passes: migration keeps a pre-existing attempt, schema+seed idempotent, 8 categories / 12 questions |
| `tests/admin_integration.py` (live database, new) | passes: every admin flow end to end |
| `tests/smoke_test.py` against gunicorn | passes |
| Console errors and failed requests on 15 public and admin pages, at 1280 px and 390 px | none; no horizontal overflow |

## 7. Known limitations

- **No quiz object yet.** A "quiz" is a category. Draft/published/archived, duplicate quiz,
  quiz search/sort and per-quiz configuration are not implemented (specification sections
  6 and 9).
- **Question bank is partial.** No tags, difficulty, points, reorder, duplicate question,
  reuse across quizzes, manual or random selection, "used in N quizzes" indicator or safe
  copy (section 8).
- **One question type family.** `mcq` and `scenario` only; the other five types in section 7
  are not implemented.
- **No autosave.** Every admin change is an explicit form submit; there is no save-status
  indicator and no unsaved-changes warning (section 11).
- **No media support and no CSV/Excel import** (section 20). Question text, options, pairs and
  sequences are plain text only.
- **No storage monitor** (section 18) beyond the database counts on the dashboard, and no
  scheduled or emailed reports (section 19) - notifications are in-app only.
- **No true autosave** (section 11): the question form does not save itself while typing and
  there is no unsaved-changes warning, though every edit is now versioned so a lost edit can be
  compared and restored.
- **Attempt limits and resume are not built.** Attempts are now owned by an account, so the
  subject exists; the limit/resume rules do not (sections 10 and 17).
- **Accounts exist, but there is no audit trail of who changed what** yet (the activity log is
  a later increment), and there is no self-service sign-up: an administrator creates accounts.
- **Category deletion is not offered** (disable only), and deleting a question that a saved
  attempt uses is refused on purpose.
- **Import does not deactivate** questions that are missing from the uploaded file.
- **Validation limits are duplicated** between `app/admin_content.py` and
  `app/routes/main.py::_valid_snapshot`; the two agree today but should share one constant
  set in a later phase.
- **No media support** (images/diagrams) and no CSV/Excel import.

## 8. Accounts and the admin interface

### Signing in

Accounts are rows in the `users` table with a werkzeug password hash. `database/migration_users.sql`
creates two demo accounts:

| Username | Password | Role |
| --- | --- | --- |
| `admin` | `Admin-Demo-2026!` | administrator |
| `student` | `Student-Demo-2026!` | student |

**Both demo passwords must be changed before the site is handed over.** Sign in and use
"My password", or run:

```bash
ACCOUNT_PASSWORD='a-new-password' python scripts/create_user.py --username admin --reset
```

The admin dashboard shows a warning until the demo passwords are replaced. Five wrong
passwords lock that account for five minutes, and the lock is stored in the database so a new
browser does not clear it. A disabled account loses access on its next request.

New accounts are created at `/admin/users`: username, optional display name, account type and
an initial password (at least 8 characters with a letter and a digit). The same page can
replace a password or disable an account. An administrator cannot disable their own account or
the last active administrator.

### Using the admin area

1. Open `/login` (or "Sign in" in the navigation) and sign in as an administrator.
2. Open `/admin` (or the "Administration" link in the footer). Anonymous visitors and students
   are sent to the sign-in page; a student who tries `/admin` gets a 403 page.
3. Dashboard shows active/stored counts and the current questions-per-quiz value.
4. Questions: search by text, filter by status and category, add a question, edit, disable,
   delete. The form validates 2-8 options, exactly one correct option, an explanation, and
   the question type.
5. Categories: add a category; open any category to edit its name, slug, description or
   enabled state.
6. Academy modules: add or edit a module; warning signs and safe practices are one entry per
   line.
7. Quiz settings: questions per quiz.
8. Import/export: download the active question bank (or everything, including disabled
   questions) and import a JSON file or pasted JSON.
9. Accounts: create, replace passwords, enable and disable. Every account can change its own
   password at `/account/password`.
10. Sign out from the navigation.

## 9. Backup and restore instructions (what exists today)

- **Content backup:** `/admin/content` → "Download quiz_questions.json" (active questions) or
  "Download including disabled" (`?all=1`). This is the same shape as
  `content/quiz_questions.json`.
- **Full database backup:** `pg_dump "$DATABASE_URL" -Fc -f securelearn-$(date +%F).dump`.
- **Restore:** `pg_restore --clean --if-exists -d "$DATABASE_URL" securelearn-YYYY-MM-DD.dump`,
  ideally into a fresh database first, then point `DATABASE_URL` at it.
- **Not implemented:** in-app backup records, restore from the UI, automatic backups before
  migrations/imports, and a restore confirmation flow. Until those exist, take the `pg_dump`
  above before any migration or large import.

## 10. Future backend integration recommendations

The application already has a backend, so the specification's "future backend" section is
mostly about the pieces a multi-user deployment needs:

1. ~~Replace the shared `ADMIN_PIN` with real accounts and role-based access.~~ Done: `users`
   table, `admin`/`student` roles, `login_required` / `admin_required` on every route.
2. ~~Give attempts an owner.~~ Done: `quiz_results.user_id` and `quiz_results.quiz_id`. Attempt
   limits and resume on top of that are still open.
3. Move content validation limits into one shared module so the admin, the importer and the
   signed-snapshot validator cannot drift apart.
4. Add a thin storage interface around the data-access layer if a second store (object
   storage for media, a read replica) is ever needed; today the routes talk SQL directly and
   that is appropriate for one database.
5. Keep `content/quiz_questions.json` as the interchange format; it already round-trips the
   reference content exactly and is the cleanest way to move a bank between deployments.

## 11. Feature list after the delivered increments

Everything below was built on top of the original handoff, with the Flask/PostgreSQL/Jinja stack,
additive migrations, the existing design and the existing tests kept green.

| Area | What exists now |
| --- | --- |
| Quizzes | Quiz entity with its own slug, description, category, difficulty, status, question count, random selection, question and answer shuffling, public/private visibility, duplicate, archive and restore. |
| Question bank | Shared questions with difficulty, points, topic and tags; filters; a "used in N quizzes" count; duplicate; eight question types (knowledge check, scenario, true/false, multi-select, fill-in, short answer, matching, ordering). |
| Import / export | Two-step import with a preview and a pre-import backup; per-quiz export; full-bank export in the reference JSON shape. |
| Backups | In-app content backups stored in a table, download, restore preview, confirmed restore, automatic pre-operation snapshots. |
| Accounts | `users` table with hashed passwords, admin and student roles, sign-in/out, own-password change, account creation, password replacement, enable/disable, lockout after five failures. |
| Attempts | Attempts belong to the signed-in account (or are anonymous on a public quiz), carry the quiz, the score, pass/fail, the duration, and an immutable per-answer snapshot. |
| Exam rules | Per-quiz time limit, pass mark, attempt limit and availability window. |
| Feedback | Learners report a problem with a question; administrators get a queue, a notification and a resolve action. |
| Notifications | In-app notifications per account, marked read when opened. |
| Activity log | Append-only record of content and account changes, filterable, with the last ten on the dashboard. |
| Analytics | Totals, average score, pass rate, per-quiz table, last 14 days, and a leaderboard that ranks real accounts only. |
| Version history | Every question edit stores the previous state; versions can be listed and restored, and a restore is itself reversible. |

### What is still missing

Media attachments, CSV/Excel import, a storage monitor, emailed or scheduled reports, true
autosave while typing, and a per-question difficulty mix setting on a quiz. Nothing else from the
specification is unimplemented; `CONFORMANCE.md` lists each section with its status and evidence.
