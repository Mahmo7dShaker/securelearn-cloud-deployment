# ADR-0001: Flask and PostgreSQL Application Stack

- Status: Accepted as the current implementation baseline.
- Date: 2026-12-05
- Context: The current application source and database schema implement a Flask web service backed by PostgreSQL.
- Decision: Retain Flask as the web application framework and PostgreSQL as the persistent data store for the current SecureLearn deployment work.
- Rationale and provenance: This record documents the existing implementation. The historical selection rationale was not present in the inspected repository and is therefore not inferred here.
- Alternatives considered: Not recorded.
- Consequences: Application and deployment documentation use Flask/PostgreSQL as the current runtime contract. Any replacement requires a new decision and impact review.
- Evidence: app/__init__.py, app/db.py, requirements.txt, and database/schema.sql.
