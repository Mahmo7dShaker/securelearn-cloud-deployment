"""Append-only activity log for content and account changes."""

from flask import current_app, g

from app.db import get_db_connection

MAX_SUMMARY = 300


def record(action, entity, entity_id=None, summary=""):
    """Write one log line. A logging failure must never break the change it describes."""
    user = getattr(g, "user", None)
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO activity_log (user_id, username, action, entity, entity_id, summary)
                VALUES (%s, %s, %s, %s, %s, %s)""",
                (
                    user["id"] if user else None,
                    user["username"] if user else None,
                    str(action)[:40],
                    str(entity)[:30],
                    entity_id,
                    str(summary)[:MAX_SUMMARY],
                ),
            )
    except Exception:
        current_app.logger.exception("Activity could not be recorded.")


def recent(cursor, limit=20):
    cursor.execute(
        """SELECT id, created_at, username, action, entity, entity_id, summary
        FROM activity_log ORDER BY id DESC LIMIT %s""",
        (limit,),
    )
    return cursor.fetchall()


def search(cursor, entity=None, username=None, limit=200):
    clauses, params = [], []
    if entity:
        clauses.append("entity = %s")
        params.append(entity)
    if username:
        clauses.append("username = %s")
        params.append(username)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    cursor.execute(
        f"""SELECT id, created_at, username, action, entity, entity_id, summary
        FROM activity_log {where} ORDER BY id DESC LIMIT %s""",
        (*params, limit),
    )
    return cursor.fetchall()
