# PostgreSQL Setup — Stage 1

The Stage 1 topology runs PostgreSQL on the same Ubuntu VM as Flask and Nginx. Keep PostgreSQL bound to loopback unless the team records an approved alternative.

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

## Load the schema and synthetic questions

From the repository root after copying the source to the VM:

```bash
export PGPASSWORD='REPLACE_WITH_A_STRONG_PASSWORD'
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/schema.sql
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -v ON_ERROR_STOP=1 -f database/seed.sql
unset PGPASSWORD
```

The schema script is idempotent and includes additive migration steps for the original starter tables. The seed script uses synthetic data and avoids inserting duplicate scenario questions.

## Verify database objects and content

```bash
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -c "\dt"
psql -h 127.0.0.1 -U securelearn_app -d securelearn_db -c "SELECT c.name, COUNT(q.id) FROM categories c LEFT JOIN questions q ON q.category_id=c.id GROUP BY c.name ORDER BY c.name;"
```

Expected seed: 8 awareness categories and 12 questions (9 MCQ + 3 short scenarios). Existing stored attempts are preserved by the additive migration.

Do not expose PostgreSQL port 5432 to the host network for this single-VM Stage 1 design. Flask connects to 127.0.0.1:5432.
