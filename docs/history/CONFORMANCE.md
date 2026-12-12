# Conformance against the specification

Every section of `spec_dynamic_quiz.txt` (28 sections), with the status of what this delivery
actually does. Statuses are deliberately conservative: **DONE** means the behaviour exists and a
test or a script in this repository proves it; **PARTIAL** means the core works but a named part
does not; **NOT STARTED** means it does not exist.

Nothing here is a plan. Each line describes code that is in the delivery zip.

Evidence shorthand used below:

- `unit` - `python -m unittest discover -s tests -p "test_*.py"` (139 tests, no database)
- `admin-live` - `tests/admin_integration.py` (real PostgreSQL, disposable schema)
- `smoke` - `tests/integration_smoke.py` (real PostgreSQL, the original app flow)
- `seed` - `tests/validate_seed.py` (schema + seed idempotency, reference content intact)
- `chrome` - Chrome at 1280 px and 390 px: no console errors, no failed requests, no overflow

| # | Section | Status | What exists, and the evidence |
| --- | --- | --- | --- |
| 1 | Project Overview (stack, preservation principles) | DONE | Same Flask + PostgreSQL + Jinja + CSS app; no rebuild, no framework change. `seed` proves the 8 categories, 12 questions and 15 academy modules are unchanged; `smoke` proves the original student flow still works. |
| 2 | Project Inspection Before Development | DONE | `IMPLEMENTATION_REPORT.md` section 1-2 covers architecture, where quiz data lives, what must stay unchanged, files to modify, files untouched, compatibility risks and the chosen approach. |
| 3 | Non-Negotiable Preservation Requirements | DONE | Content preserved (`seed`), UI preserved (existing templates and stylesheet extended, not replaced), code preserved (additive routes and modules). The original `tests/` scripts still run unchanged except where they had to sign in. |
| 4 | Application Architecture (student, admin, data manager) | DONE | Student pages, admin area at `/admin` with a sub-navigation, and `app/quizzes.py` + `app/backup.py` + `app/admin_content.py` as the data layer. `unit`, `admin-live`. |
| 5 | Data Storage and Migration | DONE | PostgreSQL tables for categories, questions, quizzes, quiz membership, results, backups, accounts, tags, activity, feedback, versions. Ten additive idempotent migrations; `seed` runs schema + seed twice and proves stability. No automatic re-import of defaults after migration. |
| 6 | Dynamic Quiz Management | DONE | Create, edit, duplicate, archive, restore, delete with confirmation, statuses draft/published/archived, per-quiz slug, category, difficulty and question count. `admin-live`. |
| 7 | Dynamic Question Management | DONE | Create, edit, duplicate, disable, delete (refused when a saved attempt uses it), reorder inside a quiz, and all eight question types. `unit` (`test_question_types.py`), `admin-live`. |
| 8 | Centralized Question Bank | DONE | One `questions` table shared by quizzes; "used in N quizzes" column; edit warns when shared; duplicate to change one quiz only; filters by text, status, category, difficulty and tag. `admin-live`. |
| 9 | Advanced Quiz Configuration | PARTIAL | Per quiz: time limit, passing score, maximum attempts, allow retakes, show correct answers, show explanations, enable review, shuffle questions, shuffle answers, random selection, number of questions, mode (practice/exam), availability window, public/private. Question points are per question (1-100), not a per-quiz "points per question" field, and there is no per-quiz difficulty mix setting. Exam mode submits only when the learner submits: the timer is enforced at submission, there is no server-side auto-submit at expiry. `admin-live`. |
| 10 | Student Attempts and Results | PARTIAL | Attempts store the quiz, the account (or anonymous on a public quiz), score, correct count, pass/fail, duration and an immutable per-answer snapshot; `/history` is per account; the result page honours the review policy. No resume of an unfinished attempt and no per-student progress chart. `smoke`, `admin-live`. |
| 11 | Automatic Saving | NOT STARTED | The admin editors save on submit and every question edit is versioned, but there is no autosave while typing, no "Saving.../Saved/Save failed" indicator and no unsaved-changes warning. This needs client-side JavaScript, which the current CSP and the "no new dependencies" rule ruled out for this pass. |
| 12 | Import and Export | DONE | Two-step import with a validation preview, a confirmation checkbox and a pre-import backup; re-import updates instead of duplicating; per-quiz export; full-bank export in the reference JSON shape. `admin-live`, `unit`. |
| 13 | Backup and Restore | DONE | In-app content backups stored in a table, download as JSON, restore preview ("N added, M updated"), confirmed restore, automatic safety backup before restore and before import, retention. Documented `pg_dump`/`pg_restore` for the whole database. `admin-live`. |
| 14 | Version History | PARTIAL | Questions keep a full previous-state snapshot per edit, with author and note, listable and restorable; a restore stores the state it replaces, so it is reversible. Quiz-level and category-level history are not versioned. `admin-live`. |
| 15 | Activity Log | DONE | Append-only `activity_log` written by content and account changes, filterable by area and account, with the last ten entries on the dashboard. `admin-live`. |
| 16 | Admin Dashboard | DONE | Counts of active/total questions, categories and modules, saved attempts, open feedback, the questions-per-quiz setting and recent activity. `admin-live`, `chrome`. |
| 17 | Analytics and Learning Progress | PARTIAL | Totals, average score, pass rate, per-quiz table, last 14 days, and a leaderboard that ranks real accounts only. No per-category weakness breakdown, no per-student progress over time, no export of the analytics. `admin-live`. |
| 18 | Question Feedback and Reporting | DONE | A learner can report a problem with any question from the answer review; reports store question, attempt, reporter and message; `/admin/feedback` lists open and resolved reports and resolves them. `admin-live`. |
| 19 | In-App Notifications | DONE | Each new report creates an in-app notification for every active administrator; `/notifications` lists them and marks them read. Notifications are in-app only: no email, no scheduled digest. `admin-live`. |
| 20 | AI Quiz Generator (future extension) | NOT STARTED | Deliberately out of scope: the section is marked as a future extension and the specification says not to build it in this phase. |
| 21 | Live Updates and Synchronization | PARTIAL | Every page reads the database on each request, so a change is visible on the next load and there is no stale cached content; there is no push/websocket update and no cross-tab synchronisation. `smoke`, `admin-live`. |
| 22 | Data Security and Access Limitations | DONE | Real accounts with werkzeug password hashes, admin/student roles enforced on every route, 5-failure lockout stored in the database, CSRF token on every write, signed four-hour question snapshots, no-store and noindex on account and admin pages, security headers, server-side validation of everything the browser sends. `unit` (`test_auth.py`), `smoke`, `admin-live`. |
| 23 | Future Backend Compatibility | DONE | The app already has the backend the section anticipates: a database, an API-shaped JSON import/export, and a data layer (`app/quizzes.py`, `app/admin_content.py`, `app/backup.py`) that the routes call. `IMPLEMENTATION_REPORT.md` and `DELIVERY_REPORT.md` section 10 record what is done and what a multi-user deployment still needs. |
| 24 | Code Quality and Development Standards | DONE | Small modules with one job, no new runtime dependencies, docstrings on the data layer, validation separated from routing so it can be unit-tested without a database, 139 unit tests plus five live scripts (`integration_smoke`, `admin_integration`, `validate_seed`, `migration_check`, `content_import_check`), and `CHANGES.md` / `INCREMENTS.md` per increment. |
| 25 | Implementation Priorities (phases 1-7) | PARTIAL | Phases 1-6 are delivered (quiz entity, question bank and types, import/export, backups, attempts and exam rules, activity log, analytics, feedback, notifications, version history). Phase 7 (media, advanced integrations) is not. The increments were delivered in the phase order the section lists. |
| 26 | Testing and Acceptance Criteria | DONE | 139 unit tests with no database, five live PostgreSQL scripts (including the migration-order and content-import checks), and a Chrome pass at 1280 px and 390 px. Every increment was verified before the next one started. `TEST_RESULTS.md`, `INCREMENTS.md`. |
| 27 | Final Delivery Requirements | DONE | `DELIVERY_REPORT.md` answers the section item by item: completed features, files created and modified, migration process, content-preservation evidence, test results, known limitations, admin usage, backup instructions, future backend notes. This file adds the section-by-section conformance. |
| 28 | Final Development Instructions | DONE | Existing content, design and behaviour preserved; features introduced incrementally with additive SQL; the demo accounts are documented with a must-change instruction and their passwords are not in any chat or message. |

## Summary

| Status | Sections |
| --- | --- |
| DONE | 1, 2, 3, 4, 5, 6, 7, 8, 12, 13, 15, 16, 18, 19, 22, 23, 24, 26, 27, 28 (20 sections) |
| PARTIAL | 9, 10, 14, 17, 21, 25 (6 sections) |
| NOT STARTED | 11 (automatic saving), 20 (AI generator, a declared future extension) (2 sections) |

## What each PARTIAL section still needs

- **9 Advanced Quiz Configuration** - a per-quiz points-per-question default, a per-quiz
  difficulty mix, and a server-side timer that submits an attempt when it expires instead of
  refusing it.
- **10 Student Attempts and Results** - resume an unfinished attempt, and a per-student progress
  view over time.
- **14 Version History** - version history for quizzes and categories, not only questions.
- **17 Analytics and Learning Progress** - per-category weakness breakdown, per-student trend,
  and an export of the analytics.
- **21 Live Updates** - push or polling updates, and cross-tab synchronisation.
- **25 Implementation Priorities** - phase 7 (media attachments, CSV/Excel import).

## Migrations, in the order they must run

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
```

A fresh install needs none of them: `database/schema.sql` and `database/seed.sql` already contain
the final shape and the reference content.

## Demo accounts

| Username | Password | Role |
| --- | --- | --- |
| `admin` | `Admin-Demo-2026!` | administrator |
| `student` | `Student-Demo-2026!` | student |

Both passwords must be changed before the site is handed to anyone else: sign in and use
"My password", or run
`ACCOUNT_PASSWORD='a-new-password' python scripts/create_user.py --username admin --reset`.
The admin dashboard warns until they are replaced.
