# PostgreSQL Setup — Stage 1

The Stage 1 target topology runs PostgreSQL on the same Ubuntu VM as Flask and Nginx. Keep PostgreSQL bound to loopback unless an approved deployment design requires otherwise.

## Install and verify

```bash
sudo apt update
sudo apt install -y postgresql postgresql-contrib
sudo systemctl enable --now postgresql
sudo systemctl status postgresql --no-pager
sudo -u postgres psql -c "SELECT version();"
```

## Create the application role and database

Run the following from the VM. Replace the placeholder with a strong, unique password; do not paste the real value into source control or a team chat.

```bash
sudo -u postgres psql
```

In the PostgreSQL prompt:

```sql
CREATE ROLE securelearn_app WITH LOGIN PASSWORD 'REPLACE_WITH_A_STRONG_PASSWORD';
CREATE DATABASE securelearn_db OWNER securelearn_app;
\q
```

If the role or database already exists, inspect it and alter it deliberately rather than blindly re-running CREATE statements.

## Load schema, seed data, and current awareness content

From the repository root after copying the source to the VM:

```bash
export PGPASSWORD='REPLACE_WITH_A_STRONG_PASSWORD'
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/schema.sql
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/seed.sql
unset PGPASSWORD
```

After installing the Python dependencies and configuring DATABASE_URL, run the content importer as the application service account:

```bash
.venv/bin/python scripts/import_awareness_content.py
```

The initial SQL seed contains legacy demonstration data. The importer activates the current reference content: 15 Academy modules and 32 active questions across 10 categories (14 scenario-style and 18 direct knowledge MCQs). Run the importer after schema and seed initialization, and repeat it after deploying a revision that updates the versioned content.

## Verify database objects and content

```bash
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -c "\dt"
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -c "SELECT COUNT(*) FROM awareness_modules;"
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -c "SELECT COUNT(*) FROM questions WHERE is_active = TRUE;"
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -c "SELECT COUNT(*) FROM categories;"
```

Expected current imported content: 15 modules, 32 active questions, and 10 categories. Existing stored attempts are preserved by the additive schema changes and importer behavior.

Do not expose PostgreSQL port 5432 to the host network for this single-VM Stage 1 design. Flask connects to 127.0.0.1:5432.
