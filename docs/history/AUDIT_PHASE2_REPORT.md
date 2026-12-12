# SecureLearn — Audit Phase 2 (fixes)

Answers `SecureLearn_Application_Audit_Phase1.md` item by item. Every fix below was made in the
working tree, has a regression test, and was verified against a live PostgreSQL database. Where
the Phase 1 report and the code disagreed, the code was inspected first and the disagreement is
recorded rather than worked around.

Test commands used for every row:

```
python -m unittest discover -s tests -p "test_*.py"          # 139 tests, no database
DATABASE_URL=... python tests/admin_integration.py           # live PostgreSQL, disposable schema
DATABASE_URL=... python tests/integration_smoke.py           # live PostgreSQL, original flow
SEED_TEST_DATABASE_URL=... python tests/validate_seed.py     # schema + seed idempotency
DATABASE_URL=... python tests/migration_check.py             # legacy + fresh migration order
DATABASE_URL=... python tests/content_import_check.py        # fresh install + content importer
```

---

## P0 — Existing-database migration sequence fails

**Confirmed.** `database/migration_quizzes_backups.sql` inserted into `quizzes.is_public`, a
column that only arrives in `migration_users.sql`, which the documented order runs later. On an
existing database the sequence stopped with `UndefinedColumn`.

**Fix**
- `database/migration_quizzes_backups.sql`: the seed no longer names `is_public`; the later
  migration marks every existing quiz public, which is where that decision belongs.
- `scripts/migrate.py` (new): applies the migrations in an explicit dependency order, records
  each one in a `schema_migrations` ledger, and can print `--status`. Filename order is not
  dependency order, and the script no longer pretends it is.
- `CHANGES.md`: the command list now matches the twelve files that exist, and documents the
  runner.

**Regression test** `tests/migration_check.py` (new): builds a *legacy* schema from the original
handoff `schema.sql` + `seed.sql`, applies all twelve migrations in order, then applies them a
second time, and asserts categories, questions and existing attempts are all still there and
every question has `correct_options`. It does the same for a *fresh* install. Result:
`PASS: legacy ... PASS: fresh ... MIGRATION_CHECK_PASSED`.

---

## P1 — Shuffling answers can produce incorrect grading

**Confirmed, and worse than reported for multi-select.** `build_quiz_snapshot()` remapped
`correct_option` but left `correct_options` (the field the grader uses for multi-select) and
`correct_order` pointing at the old positions, so shuffling answers could mark a correct
multi-select answer wrong.

**Fix** `app/quizzes.py`: one permutation is computed and inverted once, then applied to
`options`, `correct_option`, `correct_options` and `correct_order` together.

**Regression test** `tests/test_quiz_settings.py::ShuffleTests` (new): for every answer-bearing
type, shuffles with a fixed seed and asserts the option the snapshot calls correct is the same
text the question was authored with, and that a submission built from the snapshot scores 100%.
The live script also submits a shuffled multi-select quiz end to end.

---

## P1 — Quiz settings checkboxes are parsed incorrectly

**Confirmed.** Every checkbox is preceded by a hidden `value="0"` input. `request.form.get()`
returns the *first* value, so a checked box (`["0", "1"]`) was read as `"0"`. In the real UI,
ticking "shuffle answers", "random selection", "allow retakes", "show correct answers",
"show explanations", "enable review" or a question's "active" flag had no effect.

**Fix**
- `app/quizzes.py`: `_flag(form, key)` and `_flag_true_by_default(form, key)` now use
  `form.getlist(key)` and treat any truthy value as checked.
- `app/admin_content.py`: the same helper replaces `form.get(...)` for `is_active` and for the
  multi-select `correct_option_<n>` boxes.
- `is_public` deliberately defaults to **false** when a form omits it (a new quiz is private),
  while the review flags default to **true** (old behaviour preserved).

**Regression test** `tests/test_quiz_settings.py` (new): posts a browser-shaped form
(`0` then `1`) for every setting and asserts each one is stored true, then posts only `0` and
asserts each is stored false, then re-reads the row to prove persistence.

---

## P1 — Backup/restore is not a full-fidelity backup

**Confirmed.** `build_payload()` omitted `correct_options`, `accepted_answers`, `match_pairs`
and `correct_order`, and every exam/review setting on a quiz. A restore silently downgraded a
multi-select, matching, text or closed-book quiz. The per-quiz export had the same gap.

**Fix**
- `app/backup.py`: format version 2. `build_payload()` serialises every managed field, including
  `isPublic`, `timeLimitMinutes`, `passingScore`, `maxAttempts`, the availability window, `mode`,
  `allowRetakes`, `showCorrectAnswers`, `showExplanations` and `enableReview`.
- `restore_payload()` writes them all. For a version 1 payload (taken before this fix) the
  advanced answer columns are left as they are (`COALESCE`) instead of being blanked, so an old
  backup can never silently destroy a question's answer key.
- `app/quizzes.py::export_quiz_payload()` exports the same fields.

**Regression test** `tests/admin_integration.py` (backup fidelity block): takes a backup, asserts
`formatVersion == 2`, that a fill-in question carries `acceptedAnswers` and a matching question
its pairs, and that the closed-book quiz carries `isPublic false`, `mode exam`,
`enableReview false`; then nulls those columns in the database, restores, and asserts they are
back. Result: `POST /admin/backups/<id>/restore: text answers, pairs and quiz rules all come back`.

---

## P1 — `allow_retakes` is stored but not enforced

**Confirmed.** The student flow only checked `max_attempts`.

**Fix** `app/routes/main.py`: one helper, `_allowed_attempts(context)`, defines the rule —
retakes off means exactly one attempt, otherwise `max_attempts` or unlimited — and it is applied
both when the quiz page is opened and inside the submission transaction. The submission check
takes a row lock on the account first, so two tabs cannot both slip past the limit.

**Regression test** `tests/admin_integration.py`: the closed-book quiz is created with
`allow_retakes` off and no `max_attempts`; a second attempt is refused and no extra row is
written. The exam quiz proves the `max_attempts = 1` path.

---

## P1 — Attempt tokens can be replayed

**Confirmed.** The same signed snapshot could be submitted twice, producing duplicate results.

**Fix**
- `database/migration_attempt_lifecycle.sql` (new): `quiz_results.attempt_token` (unique),
  `access_token` (unique) and `status`.
- `app/routes/main.py`: each rendered quiz page carries its own `attempt_nonce`. The insert is
  `INSERT ... ON CONFLICT (attempt_token) DO NOTHING RETURNING id`; when nothing is returned the
  submission is refused with "This attempt was already submitted" and no row is written.

**Regression test** `tests/admin_integration.py`: after a successful submission the same form is
posted again and the attempt count is asserted unchanged.

---

## P2 — Duplicate function definitions

**Confirmed.** `availability_problem()` and `attempts_used()` were each defined twice in
`app/quizzes.py`. **Fix:** the duplicates are removed; one definition of each remains.

**Regression test** `tests/test_quiz_settings.py::StructureTests` scans the delivered Python for
duplicate top-level function names, so the same mistake cannot come back silently.

---

## P2 — Duplicate schema declaration

**Confirmed.** `awareness_modules` was declared twice in `database/schema.sql`. **Fix:** one
`CREATE TABLE IF NOT EXISTS` plus the additive `ALTER`s; the second declaration is gone.

**Regression test** `tests/test_quiz_settings.py::StructureTests` asserts each `CREATE TABLE IF
NOT EXISTS` appears once in `schema.sql`.

---

## P2 — Weak backup payload validation

**Confirmed.** `bool(row.get(...))` turned the string `"false"` into `True`, and over-long or
duplicate values were truncated instead of rejected.

**Fix** `app/backup.py::validate_payload()`: every boolean must be a real JSON boolean (a string
is an error, and the default is used so nothing silently flips), `questionsPerQuiz` must be an
integer 1–10, the numeric quiz settings must be integers in range or null, and the availability
window must parse as `YYYY-MM-DD HH:MM`. The advanced answer fields are validated by
`admin_content.normalize_question_record()`, which now also understands text, matching and
ordering questions, so an incomplete backup is refused before anything is written.

**Regression test** `tests/admin_integration.py`: a payload with `"shuffleAnswers": "false"` is
reported instead of applied; `tests/test_question_bank.py` covers the strict per-question rules.

---

## P2 — Authentication timing mitigation is ineffective

**Confirmed.** The embedded `_DUMMY_HASH` was malformed, so `verify_password()` returned
immediately for an unknown username.

**Fix** `app/auth.py`: a real scrypt hash of a random throwaway password, verified to work
(`verify_password(_DUMMY_HASH, "anything")` is False and its own password returns True). An
unknown username now costs the same scrypt work as a wrong password, and the error message is
still identical for both.

**Regression test** `tests/test_auth.py::test_unknown_username_costs_the_same_work` (new) asserts
the dummy hash is valid and that the message for an unknown user equals the message for a wrong
password.

---

## P2 — Anonymous result pages are enumerable

**Confirmed.** `/results/<id>` served any anonymous attempt to anyone who guessed the sequential
id. This was an implicit privacy decision, now made explicit.

**Fix** `app/routes/main.py` + `migration_attempt_lifecycle.sql`: every attempt gets an
unguessable `access_token`, and the redirect after submission carries it (`/results/7?t=…`).
An anonymous attempt opens only with its own token; an owned attempt opens for its owner or an
administrator; a missing or wrong token returns **404**, not 403, so the page does not confirm
that the id exists.

**Regression test** `tests/admin_integration.py`: an anonymous attempt opens with `?t=`, returns
404 without it, and another student gets 404 too; an owned attempt is 403 for a stranger and 200
for the owner and an administrator.

---

## P3 — Documentation inconsistent with the implementation

**Confirmed** for the two examples given. **Fix:** the quiz form no longer says the exam rules are
"arriving"; `CHANGES.md` says twelve migrations and lists twelve, with the runner documented.
`CONFORMANCE.md`, `DELIVERY_REPORT.md` and `INCREMENTS.md` were regenerated from the current code
as part of this pass.

---

## Additional issues found while fixing the above

| Issue | Where | Fix |
| --- | --- | --- |
| A quiz could not be made public or private from the admin UI at all: `is_public` had no form field and was never written by create/edit | `admin_quiz_form.html`, `admin_quizzes.py`, `quizzes.py` | Checkbox plus hidden input, validated, written on create, edit and duplicate; new quizzes default to private |
| The question-bank import rejected text, matching and ordering questions (they have no option list) | `admin_content.normalize_question_record()` | Understands `accepted_answers`, `match_pairs` and `correct_order`, validates them strictly and stores them |
| A per-quiz export could not rebuild a text, matching or ordering question | `quizzes.export_quiz_payload()` | Exports every answer field and every quiz setting |
| The attempt-limit message said "1 attempts" | `main.py` | Reads "1 attempt(s)" and states the quiz title |
| `tests/migration_check.py` would have run migrations in alphabetical order, which is the bug it exists to catch | new script | Uses the explicit order from `scripts/migrate.py` |

---

## P1 — A fresh install following the README ended with quizzes that had no questions

Found while re-running the suites; not in the Phase 1 report.

**Confirmed.** `scripts/import_awareness_content.py` deactivated *every* question
(`UPDATE questions SET is_active=FALSE`) and then activated only the 32 reference questions.
`schema.sql` and `seed.sql` link each quiz to the questions that existed at seed time, so after
the documented three steps (`schema.sql` -> `seed.sql` -> `import_awareness_content.py`) all
eight published quizzes had zero active linked questions. `/quiz?category=phishing` answered
`404 No active questions in this quiz.` and the six categories the import adds had no quiz at
all. The state was reproducible from an empty schema every time.

**Fix**
- `scripts/import_awareness_content.py`: the deactivation is scoped to the categories this
  content owns, so demo questions in categories the reference does not cover stay live and no
  row is deleted. After activating, the importer gives every category with active questions a
  published quiz and links the active questions into the quiz that owns their category, both
  `ON CONFLICT DO NOTHING`. It then refuses to finish if any published quiz is left empty.
- `app/routes/main.py`: a published quiz that has no questions now renders the quiz list with a
  notice instead of a bare 404, so a retired question bank cannot dead-end the learner.

**Regression test** `tests/content_import_check.py` (new): builds a throwaway schema from
`schema.sql` + `seed.sql`, runs the importer, and asserts every published quiz serves at least
one active question (`phishing=4`, `passwords=3`), then re-runs the importer and asserts the
quiz and link counts do not change. Result: `CONTENT_IMPORT_CHECK_PASSED`. Before the fix the
same assertions fail with every quiz at zero.

---

## Tests run in this pass (actual output)

| Command | Result |
| --- | --- |
| `python -m unittest discover -s tests -p "test_*.py"` | `Ran 139 tests in 2.418s ... OK` (`test_quiz_settings.py` adds the checkbox, shuffle and structure tests; `test_auth.py` adds the timing test) |
| `DATABASE_URL=... python tests/admin_integration.py` | `ADMIN_INTEGRATION_TESTS_PASSED`, including the new replay, ownership, anonymous-link, backup-fidelity and review-policy blocks |
| `DATABASE_URL=... python tests/integration_smoke.py` | `INTEGRATION_TESTS_PASSED` |
| `SEED_TEST_DATABASE_URL=... python tests/validate_seed.py` | `PASS: 8 categories and 12 active questions` |
| `DATABASE_URL=... python tests/migration_check.py` | `PASS: legacy ... PASS: fresh ... MIGRATION_CHECK_PASSED` |
| `DATABASE_URL=... python tests/content_import_check.py` | `PASS: 14 published quizzes all serve active questions (phishing=4, passwords=3) ... CONTENT_IMPORT_CHECK_PASSED` |

## Remaining issues (not fixed, with the reason)

- **Autosave while typing** (Phase 1 §11): needs client-side JavaScript, which the project's CSP
  and the no-new-dependencies rule exclude. Every question edit is versioned instead, so a lost
  edit can be inspected and restored.
- **Media attachments and CSV import** (spec §20 / §25 phase 7): not built.
- **A server-side timer that submits an attempt at expiry**: the limit is enforced at submission
  (a late attempt is refused and not saved), but nothing submits on the learner's behalf.
- **Quiz and category version history**: only questions are versioned.
- **Docker build and a full browser pass in the review environment**: the Phase 1 report could not
  run them either; here the browser pass was run against the live app at 1280 px and 390 px for
  the admin and student pages, and the Docker files were left unchanged.
