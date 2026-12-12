# Stage 1 / VM Database Foundation — Migration and Application Validation

**Date:** 2026-12-12 (Africa/Cairo)
**VM:** Ubuntu 26.04.1 LTS on VMware Workstation
**Repository revision used:** `c793c8a` (local main)
**Database:** `securelearn_db` on PostgreSQL 18.6
**Scope:** Existing database upgrade, data preservation, application-level validation. No database replacement was performed.

## Database identity and baseline

The existing database was retained. Before migration, it contained 6 public tables: `categories`, `questions`, `quiz_results`, `result_answers`, `result_category_scores`, and `awareness_modules`.

The pre-migration custom-format backup was created at `~/securelearn-backups/securelearn_db_pre_migrations.dump` and validated with `pg_restore -l`. The archive was retained with mode 0600.

Pre-migration row counts:
- categories: 14
- questions: 44
- quiz_results: 1
- result_answers: 4
- awareness_modules: 15
- result_category_scores: 0

## Migration execution

All 14 SQL migrations in the repository's documented order completed successfully on the existing `securelearn_db` database. A `schema_migrations` ledger now records each migration filename and application timestamp. The migration script is `scripts/migrate_vm.sh`.

The LMS migration was corrected before execution so it does not reset the visibility of existing quizzes after the user migration establishes their public status.

The application role `securelearn_app` was granted the required database schema, table, sequence, and migration-ledger privileges. It was not made a PostgreSQL superuser.

## Post-migration verification

Verified results:
- 14 migration entries recorded.
- categories: 19
- questions: 44 (preserved)
- quizzes: 10
- users: 2 (seeded admin and student accounts)
- awareness_modules: 15 (preserved)
- quiz_results: 1 (preserved)
- result_answers: 4 (preserved)
- lessons without a course: 0
- temporary integration-test schemas remaining: 0
- application role can read/write application tables and access the migration ledger.

## Automated validation

Executed using the existing project virtual environment:
- Unit tests: **141 passed**.
- Admin integration tests: **passed**. These created and removed an isolated temporary schema.
- LMS progress integration tests: **passed**. These created and removed an isolated temporary schema.
- Content import/idempotency check: **passed** (15 modules, 32 active questions, 10 categories, 14 scenario questions; 14 published quizzes).
- Python compile check: **passed**.
- Migration check: **SKIPPED** because the optional original handoff schema directory `/home/mahmoudshaker/orig/database` is absent.

The live database row counts were checked again after tests and remained unchanged. No temporary test schemas remained.

## Security and deployment limitations

- The seeded `admin` and `student` accounts still exist. A strong replacement administrator password was **not** generated or applied in this validation run. Rotate the seeded credentials before exposing the service.
- The existing application environment file is outside this repository at `/home/mahmoudshaker/work/securelearn-pr2/.env`; it was used for validation only. No secret values were copied into Git.
- PostgreSQL is active and accepts local connections. Nginx is not installed; the `securelearn` systemd unit is absent. Gunicorn was not found on the system PATH (the existing venv was used for tests).
- The VM disk is 20 GB with approximately 469 MB free (98% used). Do not install deployment packages or start Minikube until disk capacity is safely addressed.
- The guest is VMware, while the Stage 1 proposal explicitly specifies VirtualBox. Course acceptance of VMware as an equivalent remains to be confirmed.
- Host-browser access, Nginx proxying, VM quiz workflow, service restart, and reboot acceptance were not demonstrated.

## Acceptance assessment

**Database upgrade and automated application validation: PASS.**
**Full Stage 1 VM deployment: NOT ACCEPTED / INCOMPLETE.**
The application service, Nginx, host-browser workflow, restart/reboot evidence, and virtualization-platform approval remain open.

No production or course-stage acceptance is claimed beyond the checks listed above.
