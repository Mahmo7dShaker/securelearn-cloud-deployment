# Stage 1 Execution Plan - Application Only

**Boundary:** No Ubuntu, VM provisioning, Nginx deployment, Docker, Kubernetes, or Hybrid integration.

## Work sequence
1. Implement Flask application factory, routes, templates, frontend assets, and runtime configuration.
2. Add 15 Academy modules and 32 quiz questions (18 MCQ, 14 scenario-style) across 10 categories.
3. Add PostgreSQL schema/seed and the idempotent content importer.
4. Implement topic selection, quiz rendering, server-side validation/scoring, feedback, anonymous persistence and immutable result snapshots.
5. Apply application controls: CSRF validation, signed time-limited quiz snapshots, strict form validation and parameterized SQL.
6. Run unit/integrity checks and disposable-database integration/schema checks.
7. Publish an application handoff with revision, setup instructions, environment contract, test output and known limitations.

## Acceptance criteria
| ID | Criterion | Verification | Evidence | State |
|---|---|---|---|---|
| APP-01 | Flask app and documented routes work | Local route/smoke checks | `TEST_RESULTS.md` | Tested |
| APP-02 | Academy contains 15 modules | Validate JSON/importer output | `TEST_RESULTS.md` | Tested |
| APP-03 | Quiz bank is 32 questions: 18 MCQ and 14 scenarios across 10 categories | Validate JSON/importer/database counts | `TEST_RESULTS.md` | Tested |
| APP-04 | Topic quiz validates and scores server-side | Unit/integrity and disposable DB tests | `TEST_RESULTS.md` | Tested |
| APP-05 | Historical result uses its submitted question snapshot | Integrity tests and DB integration | `TEST_RESULTS.md` | Tested |
| APP-06 | Schema, seed and importer are repeatable | Disposable PostgreSQL validation | `TEST_RESULTS.md` | Tested |
| APP-07 | Runtime contract and handoff are documented | Review app handoff | `docs/application-handoff.md` | Implemented |
| APP-08 | Receiver accepts application revision | Receiver reproduces checks and records decision | `docs/handoff_log.md` | Pending |

Full manual WCAG 2.2 AA and verified screen-reader acceptance remain open. No VM or infrastructure acceptance is claimed by Stage 1.

## Handoff
The current proposed application revision is PR #2 (`feature/application-reconciled`). The receiver must verify the immutable commit and record a decision in `docs/handoff_log.md`.
