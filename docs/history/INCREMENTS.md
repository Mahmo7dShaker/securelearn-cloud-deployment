# Increment reports

One section per delivered increment: what shipped, what the SQL adds, what the tests cover,
and what is still open. Written to match what was actually run.

---

## Increment 1 — A: backup and restore, B: quiz entity, C: import preview and per-quiz export

### A. Backup and restore

- New `content_backups` table. A backup is one JSON document holding categories, questions,
  academy modules, quizzes, quiz membership and settings.
- `/admin/backups`: create a backup (with an optional label), list stored backups with size
  and content counts, download one as JSON, delete one with a confirmation checkbox, and
  restore one.
- Restore is two-step: the first POST shows exactly what would be added or updated and
  requires a confirmation checkbox. Applying it takes an automatic `pre_restore` backup
  first, then applies in one transaction. It never deletes questions, categories or modules;
  quiz membership is reconciled to match the backup.
- Automatic backups are also taken before applying an import (`pre_import`).
- Retention: the newest 20 backups are kept, older ones are pruned on creation.

### B. Quiz entity and per-quiz settings

- New `quizzes` table (slug, title, description, category, difficulty, status,
  questions per quiz, random selection, shuffle questions, shuffle answers, timestamps) and
  `quiz_questions` (quiz, question, position). A question can belong to several quizzes
  without being copied.
- Migration seeds one published quiz per category that has active questions, so the student
  interface shows the same 10 topics with the same questions as before.
- `/admin/quizzes`: list with search, status filter and sort; create, edit, duplicate,
  publish, unpublish, archive, restore, delete (confirmation required, questions kept).
- `/admin/quizzes/<id>/questions`: membership list in order, add one question from the bank,
  add every active question from the quiz's category, move up/down, remove. A question
  written from inside a quiz is added to it automatically.
- Enforced settings: questions per quiz (1-10), random selection, shuffle questions, shuffle
  answers. The last three are applied when the quiz page builds its snapshot, so the signed
  snapshot still freezes exactly what the student saw (including a remapped correct option
  after shuffling answers).
- Student side: `/quiz` lists published quizzes; `/quiz?category=<slug>` resolves a quiz by
  its own slug and falls back to a category slug, so every existing link keeps working.

### C. Import preview, confirmation, per-quiz export

- Import is now two steps: `/admin/content/import` validates the document and renders a
  preview ("N would be added, M would update an existing question, K new categories"), and
  `/admin/content/import/apply` applies it only after the confirmation checkbox. The apply
  step re-validates the document and takes an automatic backup before writing.
- `/admin/quizzes/<id>/export` downloads one quiz with its questions in the same question
  shape as `content/quiz_questions.json`, plus the quiz's settings.

### SQL to apply

```bash
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_quizzes_backups.sql
```

Additive and idempotent: three new tables, three indexes, and the quiz seeding described
above. No existing row is deleted or rewritten. The same statements are in `schema.sql`
(tables) and `seed.sql` (seeding), so a fresh install needs nothing extra.

### Verification run in this increment

| Check | Result |
| --- | --- |
| `python -m unittest discover -s tests -p "test_*.py"` | 79 tests pass (was 64; 15 new in `tests/test_quizzes.py`) |
| `tests/integration_smoke.py` (live database, unchanged script) | passes |
| `tests/validate_seed.py` (live database) | passes; schema + seed still idempotent |
| `tests/admin_integration.py` (live database, extended) | passes: quiz CRUD, statuses, duplicate, delete guard, membership, per-quiz settings, single-quiz export, backup create/download/restore, import preview and apply |
| Migration run twice on a populated database | second run only prints "already exists"; 10 quizzes / 32 links after the first |
| Chrome check, 8 admin and public pages at 1280 px and 390 px | no console errors, no failed requests, no horizontal overflow |

### Still open from the specification

Question metadata (tags, difficulty, points, reorder), the remaining question types,
version history, autosave, attempt lifecycle (time limits, passing scores, resume),
activity log, analytics, feedback, notifications, media. Quiz JSON *import* (as opposed to
question-bank import) is not built yet; only export is.

---

## Increment D — Question bank (difficulty, points, topic, tags, reuse, duplicate)

### What changed

- A question is now its own record. `questions` gained `difficulty` (beginner / intermediate /
  advanced, default beginner), `points` (1–100, default 1) and `topic` (optional, 80 chars).
  Two new tables, `tags` and `question_tags`, give every question any number of tags.
- `/admin/questions` is a bank, not a per-category list: filters for text, status, category,
  difficulty and tag, and a "Used in" column showing how many quizzes hold the question, so a
  shared question is visible before anyone edits it.
- The edit form warns when a question is already used ("Editing it changes it everywhere it is
  used") and offers Duplicate, which copies the question, its options, its metadata and its tags
  and marks the copy with " (copy)" so the bank never shows two identical rows.
- Duplicate gives the workflow the specification asks for: to change one quiz only, duplicate the
  question, edit the copy, and swap it into that quiz.
- The question form and the question-bank import both accept `difficulty`, `points`, `topic` and
  `tags`, with server-side validation (points 1–100, known difficulty, at most 10 tags of 40
  characters). Old documents and old form posts still work: missing metadata defaults to
  beginner / 1 point / no tags, so existing content scores exactly as before.
- Scoring is now weighted by points. `app/scoring.py` gained `calculate_points_score`; the submit
  path earns `points` per correct answer and the percentage is earned points over total points.
  With every question at 1 point the result is identical to the old per-question percentage, so
  all existing results and tests keep their numbers.
- Backup and restore carry the new fields, and the restore path rewrites tags, so a restore
  returns the bank exactly as it was backed up.

### SQL to apply

```bash
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_question_bank.sql
```

Additive and idempotent: three columns with defaults, two tables, two indexes. Existing rows keep
their content and get beginner / 1 point. The same DDL is appended to `database/schema.sql`.

### Verification run in this increment

| Check | Result |
| --- | --- |
| `python -m unittest discover -s tests -p "test_*.py"` | 92 tests pass (was 79; 13 new in `tests/test_question_bank.py`) |
| `tests/integration_smoke.py` (live database) | passes; anonymous attempts and snapshots unchanged |
| `tests/validate_seed.py` (live database) | passes; schema + seed still idempotent |
| `tests/admin_integration.py` (live database, extended) | passes, now also: metadata stored, tag filter narrows the bank, duplicate copies the tags, and a 3-point + 1-point quiz submitted with only the 3-point answer correct scores 75% |
| Fresh database from `schema.sql` + `seed.sql` + all three migrations | 12 questions all active, 8 quizzes, 12 links, every question beginner / 1 point |
| Migration applied twice to a populated database | second run is a no-op |
| Chrome check at 1280 px and 390 px on `/admin/questions` and the question form | no console errors, no failed requests, no horizontal overflow |

### Still open from the specification

Question types beyond MCQ and scenario, media attachments, version history, autosave, the attempt
lifecycle (time limits, passing score, resume), activity log, analytics, feedback, notifications,
and quiz JSON import (export exists).

---

## Increment E — Real accounts (admin and student) in place of the shared PIN

### What changed

- Accounts live in a `users` table: case-insensitive unique username, werkzeug password hash,
  role (`admin` or `student`), active flag, failed-attempt counter, lock timestamp, last
  sign-in and password-changed timestamps. `ADMIN_PIN` is gone from the config, the code and
  `.env.example`; there is no shared secret left to set.
- `/login`, `/logout` and `/account/password` are real pages in the existing design. The
  session carries only the account id, and every request reloads the account, so disabling an
  account or changing its password takes effect on the next request instead of at the next
  sign-in.
- Five wrong passwords lock that account for five minutes. The lock is a column in the
  database, so a new browser session does not clear it. A disabled account is refused with a
  plain message; an unknown username and a wrong password give the same message.
- Every admin route requires the administrator role. A student who opens `/admin` gets a 403
  page; an anonymous visitor is sent to sign in and returned to the page afterwards. The old
  `/admin/login` address redirects to `/login` so bookmarks keep working.
- `/admin/users` lets an administrator create an account (username, display name, type,
  initial password), replace a password, and enable or disable an account. An administrator
  cannot disable their own account or the last active administrator.
- Attempts belong to an account: `quiz_results.user_id` and `quiz_results.quiz_id` are filled
  for a signed-in attempt, and `/history` shows a student their own attempts and an
  administrator every attempt. A result page opens for its owner, for an administrator, or for
  anyone when the attempt is anonymous.
- Quizzes are public or private (`quizzes.is_public`). A public quiz can still be taken
  without signing in, which keeps every existing quiz link and the anonymous practice flow
  working; the migration marks all pre-existing quizzes public. New quizzes are private unless
  the administrator marks them public.
- `scripts/create_user.py` creates or resets an account from the command line, reading the
  password from `ACCOUNT_PASSWORD` or a no-echo prompt.

### SQL to apply

```bash
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migration_users.sql
```

Additive and idempotent: one new table, two new columns on `quiz_results`, one new column on
`quizzes`, three indexes, and two seeded demo accounts inserted only when they are missing.
The same DDL is appended to `database/schema.sql` and the demo accounts to `database/seed.sql`.

### Demo accounts (change before hand-over)

| Username | Password | Role |
| --- | --- | --- |
| `admin` | `Admin-Demo-2026!` | administrator |
| `student` | `Student-Demo-2026!` | student |

They are documented in `DELIVERY_REPORT.md` and `.env.example`, and the admin dashboard shows a
warning until both passwords are replaced. Only the hashes exist in the database and in the
migration.

### Verification run in this increment

| Check | Result |
| --- | --- |
| `python -m unittest discover -s tests -p "test_*.py"` | 112 tests pass (was 92; 21 new in `tests/test_auth.py`, plus the converted admin tests) |
| `tests/integration_smoke.py` (live database) | passes; an anonymous attempt on a public quiz still works, `/history` needs a sign-in |
| `tests/validate_seed.py` (live database) | passes; schema + seed still idempotent with the users table |
| `tests/admin_integration.py` (live database, extended) | passes: seeded administrator signs in, a student is refused `/admin` and `/admin/users` with 403, accounts can be created (duplicate username and weak password refused), a replaced password signs in, an attempt belongs to its student and only that student or an administrator can open the result, a disabled account loses access on the next request, and an administrator cannot disable their own account |
| Migration applied twice to a populated database | second run is a no-op; the demo accounts are not duplicated |
| Chrome check at 1280 px and 390 px on `/login`, `/account/password`, `/admin/users`, `/admin` and `/history` | no console errors, no failed requests, no horizontal overflow |

### Still open from the specification

Question types beyond MCQ and scenario, media, version history, autosave, the attempt lifecycle
(time limits, passing score, resume), activity log, analytics, feedback, notifications, and
quiz JSON import.

---

## Increment F — True/false and multi-select questions

- `questions.correct_options INTEGER[]` holds every correct answer; `correct_option` keeps the
  first one so nothing that existed before changes. `result_answers` gained `selected_options`
  and `snapshot_correct_options`.
- True/false forces the options True/False. Multi-select takes checkboxes and needs at least two
  correct answers. A multi-select answer is correct only when the set matches exactly, so half
  an answer scores zero.
- SQL: `database/migration_question_types.sql`.

## Increment G — Fill-in, short answer, matching and ordering questions

- `accepted_answers TEXT[]`, `match_pairs JSONB` and `correct_order INTEGER[]` on questions;
  `answer_text`, `answer_json` and three snapshot columns on `result_answers`.
- Text answers are compared ignoring case and extra spaces against a list of accepted answers.
  Matching pairs are shuffled for display and graded as a mapping. Ordering items are shuffled
  and graded as a sequence. The review page shows the learner's answer in words, not indexes.
- SQL: `database/migration_more_types.sql`.

## Increment H — Exam rules per quiz

- A quiz can carry a time limit, a pass mark, an attempt limit and an availability window.
- A submission after the time limit is refused and not saved; the attempt page states the limit.
- The pass mark is recorded on the attempt (`passed`, `passing_score`) and shown on the result.
- The attempt limit counts signed-in attempts and stops the next one with a message.
- Outside the window the quiz says when it opens or that it has closed.
- SQL: `database/migration_exam_modes.sql`.

## Increment I — Activity log

- `activity_log` is append-only: who, what, which entity, when, one line of detail. Content and
  account changes write to it; a logging failure never breaks the change it describes.
- `/admin/activity` lists it with filters by area and account; the dashboard shows the last ten.
- SQL: `database/migration_activity_analytics.sql`.

## Increment J — Analytics and the leaderboard

- `/admin/analytics`: totals (attempts, signed-in attempts, average, pass rate), a leaderboard,
  a per-quiz table and the last 14 days.
- The leaderboard joins `quiz_results.user_id` to `users`, so it ranks real accounts only;
  anonymous attempts are counted in the totals and never ranked.

## Increment K — Question feedback and notifications

- Every question in an answer review has a "report a problem" form; the report stores the
  question, the attempt, the reporter and the message.
- `/admin/feedback` lists open and resolved reports and can resolve one, with a count on the
  dashboard.
- Each new report creates an in-app notification for every active administrator; `/notifications`
  lists them and marks them read.
- SQL: `database/migration_feedback.sql`.

## Increment L — Version history for questions

- Before a question is edited, its current state is stored in `question_versions` with a version
  number, the account that changed it and a note.
- `/admin/questions/<id>/history` lists the versions and can restore one. A restore first stores
  the state it replaces, so it is reversible too.
- SQL: `database/migration_version_history.sql`.

### Verification for F–L

| Check | Result |
| --- | --- |
| `python -m unittest discover -s tests -p "test_*.py"` | 124 tests pass (new `tests/test_question_types.py`) |
| `tests/admin_integration.py` (live PostgreSQL) | passes, and proves: every question type stores and grades correctly; a partly correct multi-select scores zero; a 3-point + 1-point quiz scores 75%; pass mark, attempt limit, expired time limit and availability window all behave; the activity log lists and filters changes; the leaderboard ranks accounts only; feedback is stored, notified and resolved; a question edit stores a version and the restore works and is reversible |
| `tests/integration_smoke.py`, `tests/validate_seed.py` | pass unchanged |
| Every migration applied twice | second run is a no-op |
| Chrome at 1280 px and 390 px on the new pages | no console errors, no failed requests, no horizontal overflow |

### Still open

Media attachments, CSV import, and true autosave (a draft that saves itself while typing).

---

## Increment M — Per-quiz review policy and mode (section 9)

- A quiz now carries a mode (practice or exam), `allow_retakes`, `show_correct_answers`,
  `show_explanations` and `enable_review`. The defaults keep every existing quiz exactly as it
  behaved, and a form that never sends the fields also keeps the old behaviour.
- The policy is stored on the attempt (`review_allowed`, `review_correct`,
  `review_explanations`), so a later quiz edit cannot change what a learner may see about an
  attempt already submitted.
- A learner who submits a closed-book quiz sees the score and "this quiz does not show the
  answer review"; an administrator opening the same attempt still sees the full review.
- SQL: `database/migration_quiz_display_rules.sql`.

### Verification

| Check | Result |
| --- | --- |
| `python -m unittest discover -s tests -p "test_*.py"` | 124 tests pass |
| `tests/admin_integration.py` (live PostgreSQL) | passes, and proves the closed-book quiz hides the review from the learner while an administrator still sees it, and that the three policy flags are stored on the attempt |
| `tests/integration_smoke.py`, `tests/validate_seed.py` | pass |
| Migration applied twice | no-op the second time |

## Audit round (post-delivery)

| Check | Result |
| --- | --- |
| `python -m unittest discover -s tests -p "test_*.py"` | 139 tests pass (new `tests/test_quiz_settings.py`: checkbox parsing, answer shuffling for every type, structure guards; `tests/test_auth.py` gains the timing test) |
| `python tests/migration_check.py` | twelve migrations in dependency order, legacy and fresh, applied twice, content intact |
| `python tests/content_import_check.py` | a fresh install ends with every published quiz serving active questions |
| `python tests/integration_smoke.py`, `tests/admin_integration.py`, `tests/validate_seed.py` | pass unchanged |

Every finding is listed with its file, line and regression test in `AUDIT_PHASE2_REPORT.md`.
