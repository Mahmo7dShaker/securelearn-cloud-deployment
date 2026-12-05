# Developer Changelog — SecureLearn Application

## Scope and alignment
Reviewed the implementation against the official  project baseline and `docs/implementation-plan-full.md`. The project baseline requires a modest web application and data store; the team plan explicitly excludes authentication, advanced analytics, charts and recommendation engines. The application has been brought back to that minimal scope.

## Content and learning
- Retained the 15 source-derived Academy modules.
- Retained 32 source-derived questions across 10 quiz categories.
- Classified question types accurately: 14 scenario-style questions and 18 direct knowledge MCQs.
- Corrected misleading or overly absolute wording in selected questions, including FIDO2, ransomware, AI service data handling, public Wi-Fi, WPA3 and Quishing.
- Replaced the SOC Tier 1 operations question with a user-focused suspicious-email reporting question.
- Documented source provenance and official editorial references in `docs/awareness-content-sources.md`.

## Quiz workflow
- Quiz Center now begins with topic selection.
- A selected topic shows its 3–4 available questions; all questions are no longer displayed in one long form.
- Server-side scoring returns a percentage out of 100.
- The result page shows score, correct/incorrect counts, selected/correct answers and educational explanations.
- Question type labels match the stored question type.
- Submissions are anonymous; no participant name is collected.
- Saved Results lists the latest 100 attempts and clearly states that results are shared on the demonstration instance.

## Security and integrity
- Preserved CSRF validation and signed four-hour question snapshots.
- Added strict validation for snapshot structure and every field used by grading/persistence.
- Rejects missing, duplicate, malformed and out-of-range answers.
- Rejects unexpected form fields.
- Historical answer snapshots remain immutable and reviewable.

## Compatibility
- Kept schema changes additive; legacy awareness-level and category-score columns/tables remain for compatibility but are no longer used by the application.
- Retained `/dashboard` as a redirect to `/history` for old bookproject priority.
- Preserved legacy records; no primary database migration was run.

## Verification
- Updated unit, integrity and PostgreSQL integration tests.
- Content importer validates 15 modules, 32 questions, 10 categories, correct answer indexes and question types.
- Full latest test outcomes are recorded in `TEST_RESULTS.md`.

## Source attribution
https://github.com/Ksnaik1702/Cybersecurity-Awareness-Threat-Intelligence-Dashboard

Module JSON blob: `cc482a69c07e48b3280e7950a61276427d52d6e8`
Quiz JSON blob: `76dbb81a05aee96ae00b632c8c5979c42c0c8cd2`

The team reports permission from a contributor. No root LICENSE file was visible during inspection; retain attribution and the separate permission record.

## Not included
No threat-intelligence feeds, IOC investigation, SOC dashboard, vulnerability prioritization, MITRE ATT&CK, external scanning, authentication or personal profiles. VM acceptance and Docker/Kubernetes/Hybrid deployment remain separate workstreams.
