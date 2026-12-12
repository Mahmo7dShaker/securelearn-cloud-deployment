> **Historical evidence — superseded.** This developer-workstation smoke test records the original 8-category/12-question seed and is not the current content baseline or VM deployment acceptance.

# Application Local Smoke Test (Developer Workstation)

**Environment:** Windows workstation, Python 3.13.17, PostgreSQL 19.0
**Scope:** Application/database integration only. This is not VM/Nginx acceptance evidence.

| Check | Observed result |
|---|---|
| PostgreSQL service | Running |
| PostgreSQL listener | 5432 / LISTEN |
| Application DB user/database | securelearn_app / securelearn_db |
| Database connection | Passed |
| Schema migration and seed scripts | Passed and re-runnable |
| Awareness categories | 8 |
| Active synthetic questions | 12 (9 MCQ, 3 scenario) |
| Python compile check | Passed |
| Scoring/security unit tests | 6/6 passed, including production secret enforcement |
| GET /health | HTTP 200; database connected |
| GET / | HTTP 200 |
| GET /quiz | HTTP 200 |
| GET /history | HTTP 200 |
| POST /submit | HTTP 302 to a stored result |
| GET stored result | HTTP 200 |
| Previous-attempt history | New test attempt appears |
| Invalid CSRF token | Rejected with HTTP 400 |

An early integration test found and fixed a row-factory mismatch in the database helper. The final integration test was re-run after the fix and passed. The application uses PostgreSQL row dictionaries for named access in route handlers.

**Not tested here:** Ubuntu VM boot, VirtualBox host networking, Nginx reverse proxy, host-browser access through port 80, systemd restart, VM restart, reproducibility by another team member, or VM measurements. Those remain Stage 1 integration tasks.
