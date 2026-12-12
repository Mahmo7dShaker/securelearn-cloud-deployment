# Implementation Report — Dynamic Quiz Management Platform

Required by section 2 of the specification ("Project Inspection Before Development").
It records the audit that was done on the handoff package before any code changed, and
the minimum approach chosen from it.

## 1. Existing architecture

- Flask 3.1.1 application factory (`app/__init__.py`) with one blueprint
  (`app/routes/main.py`) registered on it. `app = create_app()` at module level is the
  entry point for `flask run` and gunicorn.
- Data access is direct SQL through psycopg 3 (`app/db.py:get_db_connection`) with
  `dict_row`. No ORM, no migrations framework.
- Rendering is Jinja2: seven templates, one of them (`base.html`) holding the nav, the
  flash area and the footer; the rest extend it.
- One stylesheet (`app/static/style.css`, 168 lines, CSS variables for the palette) and
  one script (`app/static/academy.js`, a client-side filter for the Academy grid).
- PostgreSQL schema in `database/schema.sql` (idempotent, additive), demo content in
  `database/seed.sql`, reference content in `content/*.json`, importer in
  `scripts/import_awareness_content.py`.
- Security posture already in place: CSRF token in the session on every form,
  `itsdangerous` signed question snapshots with a 4-hour age limit, strict snapshot
  validation, CSP and the usual headers, anonymous attempts.

## 2. Location and structure of the quiz data

- Live quiz data lives in PostgreSQL, not in the browser:
  `categories(id, name, slug, description)` and
  `questions(id, category_id, question_text, options jsonb, correct_option,
  explanation, question_type, scenario_context, is_active)`.
- Results: `quiz_results` plus `result_answers`, which stores an immutable per-attempt
  snapshot (question text, options, correct option, explanation, type, context,
  category name) so old attempts survive content edits.
- Academy: `awareness_modules(id, title, category, summary, content_json)`.
- Reference content on disk: `content/quiz_questions.json` (32 questions across 10
  categories, 18 mcq / 14 scenario) and `content/awareness_modules.json` (15 modules).
  Both are loaded into the database by the importer script, not read at request time.
- There is no `localStorage` usage anywhere in the project (checked with a repo-wide
  search): the specification's stack line describes a different app; the delivered
  application is the Flask one the user pointed at.

## 3. Existing functionality that must remain unchanged

Home page counts and topic cards; Academy list with its search/filter; module detail
page; quiz topic picker; quiz rendering with the signed snapshot; submission, answer
validation and scoring out of 100; the result page with per-answer review; saved
results (`/history`); the legacy `/dashboard` redirect; `/health`; CSRF enforcement;
anonymous attempts; and the shape of the four-hour snapshot token.

## 4. Files that had to change

| File | Why |
| --- | --- |
| `app/__init__.py` | Register the admin blueprint, read `ADMIN_PIN`. |
| `app/routes/main.py` | Quiz size from the database setting; hide disabled categories and modules. |
| `app/templates/base.html` | Footer link to the admin area. |
| `app/templates/index.html` | Topic count derived from the data instead of the word "ten". |
| `app/templates/quiz.html` | "up to N questions" from the setting instead of a hard-coded 10. |
| `app/static/style.css` | Appended admin block (no existing rule changed). |
| `database/schema.sql` | Append the additive migration so fresh installs match. |
| `.env.example` | Document `ADMIN_PIN`. |

## 5. Files that can remain untouched

`app/db.py`, `app/scoring.py`, `app/routes/__init__.py`, all seven original templates
other than the three above, `app/static/academy.js`, `content/*.json`, `database/seed.sql`,
`scripts/import_awareness_content.py`, every test that already existed, `docs/`,
`deployment/`, `evidence/`, `handoff/`, `docker-compose.yml`, `requirements.txt` and the
Docker/Kubernetes files. The delivered archive confirms this: those files are byte
identical to the handoff.

## 6. Compatibility issues found during the audit

1. **No place for settings.** Quiz size was the constant `MAX_QUIZ_QUESTIONS = 10` in
   `main.py`. Making it editable needed storage, so `app_settings` was added; the default
   keeps today's behaviour and the snapshot validator still caps a quiz at 10.
2. **Deleting content can break history.** `result_answers.question_id` references
   `questions(id)`, so a hard delete of a used question fails. Handled by refusing the
   delete and pointing at the disable flag.
3. **Categories with no active questions already disappear** (the picker and home page
   join active questions), so an `is_active` column is enough for "available categories".
4. **Scenario questions in the reference file have `scenario_context: null`.** Requiring
   context would reject the project's own content, so it stays optional.
5. **Form body limit.** The app caps request bodies at 64 KB, which a JSON import can
   exceed; the limit is raised for that single endpoint only (512 KB, 500 questions).
6. **Legacy seed questions overlap the reference content** (same text), so an import must
   match by id or by category + question text, never blindly insert.
7. **Two category namespaces exist** (seed topics such as "Password Security" and content
   topics such as "Passwords"), so the admin must show every category, not only those with
   questions.

## 7. Minimum implementation approach chosen

- One additive SQL file plus the same statements appended to `schema.sql`: two boolean
  columns and one settings table. No table rebuilt, no column retyped, no row rewritten.
- One new blueprint (`app/routes/admin.py`) with its own templates extending
  `base.html`, so no existing page or route is restructured.
- Validation kept in a pure module (`app/admin_content.py`) and settings access in
  `app/settings.py`, both testable without a database.
- Three touch points in the existing code: quiz size, category/module visibility, and one
  footer link. Everything else is new files.
- The grading path, snapshot format and result storage were left alone.
