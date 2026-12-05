# Application Developer Handoff — SecureLearn

## Delivery status

The corrected application has been integrated into the main project directory on branch `feature/stage-1-app-handoff`. Existing user edits in the planning and testing documents were preserved. A pre-merge backup is stored outside the repository at `E:\Projects\securelearn-cloud-deployment-premerge-backup-20261205`. No commit or push has been made.

**Runtime:** Flask application factory `app:create_app()`, PostgreSQL via psycopg.
**Core routes:** `/`, `/academy`, `/academy/<id>`, `/quiz`, `/quiz?category=<slug>`, `/submit`, `/results/<id>`, `/history`, `/health`.

## Final application behavior

- Security Academy: 15 modules with search, category filtering, definitions, warning signs and safe practices.
- Quiz bank: 32 questions across 10 categories; 14 are scenario-style and 18 are direct knowledge MCQs.
- Quiz Center first presents topic selection. A selected category displays only its 3–4 available questions (maximum 10).
- The participant is not asked for a name. New attempts are stored with the neutral database label `Anonymous`.
- Scoring is calculated server-side and displayed as a percentage out of 100.
- Results show total, correct and incorrect counts, plus the exact question, selected answer, correct answer and explanation saved at submission.
- Saved Results lists the latest 100 anonymous attempts.
- The old `/dashboard` URL redirects to `/history`; analytics and recommendations are not part of the current application.
- CSRF validation, signed four-hour quiz snapshots, strict snapshot schema validation, exact submitted-field validation, duplicate-field rejection and option-range checks protect submissions.

## Content and taxonomy

- 15 Academy modules, 32 quiz questions and 10 quiz categories.
- All 10 quiz categories have an Academy learning topic.
- Five Academy topics remain learning-only because the current reference bank contains no corresponding quiz questions: Software Updates, Removable Media, Remote Work, Cloud Security and AI Scams.
- Question types are assigned per question; the result UI no longer labels every question as a scenario.
- Question wording with absolute or potentially misleading security claims was qualified. The SOC analyst role question was replaced with a user-focused incident-reporting question.

Source material:
https://github.com/Ksnaik1702/Cybersecurity-Awareness-Threat-Intelligence-Dashboard

The team reports contributor permission. No root LICENSE file was visible in the inspected repository. Keep attribution and the permission record. Official content review references are listed in `docs/awareness-content-sources.md`.

## Database behavior

`database/schema.sql` remains additive for compatibility with existing installations. Legacy `awareness_level` and `result_category_scores` schema objects are retained, but the application no longer calculates or displays those out-of-scope analytics.

Run schema, seed and content import in this order against the intended database:

```bash
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/schema.sql
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/seed.sql
python scripts/import_awareness_content.py
```

The importer is idempotent. It validates source JSON, upserts 15 modules, activates 32 approved questions and deactivates old demo questions without deleting history. Do not run it against the primary DB until its connection and target are confirmed.

## Verification performed

- Unit/integrity suite: 12/12 passed.
- PostgreSQL integration smoke and schema/seed compatibility validation against disposable test DBs: passed.
- Python compilation, JavaScript syntax and `git diff --check`: passed.
- Chrome responsive checks: 320, 360, 375, 390, 414, 430, 640, 768, 1024 and 1280 CSS px; no horizontal overflow at the tested widths.
- Keyboard-only navigation: skip link, Academy search/filter, module link, quiz radio groups and submit-button focus order tested. The four quiz answer groups were keyboard-selectable; keyboard submit activation is not claimed as passed.
- axe-core 4.10.3 WCAG 2.0/2.1/2.2 A/AA and best-practice audit: seven application routes at 390px and 1280px; final result zero violations and zero incomplete items.
- A minor empty table header was corrected to the accessible name “Actions”. The home hero uses solid navy to permit deterministic contrast evaluation.
- Windows Narrator was launched and QuickStart opened. Spoken page output was not independently verified from the remote session; NVDA, JAWS and VoiceOver were not tested.
- Primary database was not migrated or changed.

## Remaining limitations

- No authentication or private per-user history; attempts are anonymous and shared on the demonstration instance.
- Five Academy topics do not have corresponding quiz questions in the source bank.
- Content is educational, not professional incident-response instruction.
- Full manual WCAG 2.2 AA review and verified screen-reader testing remain open. Automated axe results are not a conformance certificate.
- Ubuntu VM/Nginx, Docker, Kubernetes and Hybrid acceptance are deployment tasks and are not certified by this application handoff.
