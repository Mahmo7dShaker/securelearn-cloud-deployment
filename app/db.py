"""PostgreSQL connection helpers."""

import psycopg
from flask import current_app
from psycopg.rows import dict_row


def get_db_connection():
    database_url = current_app.config.get("DATABASE_URL")
    if not database_url or "CHANGE_ME" in database_url:
        raise RuntimeError("DATABASE_URL is not configured with valid credentials.")
    return psycopg.connect(
        database_url,
        row_factory=dict_row,
        connect_timeout=5,
    )
