"""In-app notifications: one row per account, read or unread."""

from flask import current_app

from app.db import get_db_connection


def notify_admins(body, link=None):
    """Tell every active administrator about something that needs attention."""
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO notifications (user_id, body, link)
                SELECT id, %s, %s FROM users WHERE role = 'admin' AND is_active = TRUE""",
                (body[:300], (link or "")[:200]),
            )
    except Exception:
        current_app.logger.exception("Notifications could not be created.")


def unread_count(cursor, user_id):
    cursor.execute(
        "SELECT COUNT(*)::int AS n FROM notifications WHERE user_id = %s AND read_at IS NULL",
        (user_id,),
    )
    return cursor.fetchone()["n"]


def for_user(cursor, user_id, limit=50):
    cursor.execute(
        """SELECT id, created_at, body, link, read_at FROM notifications
        WHERE user_id = %s ORDER BY id DESC LIMIT %s""",
        (user_id, limit),
    )
    return cursor.fetchall()


def mark_all_read(cursor, user_id):
    cursor.execute(
        """UPDATE notifications SET read_at = CURRENT_TIMESTAMP
        WHERE user_id = %s AND read_at IS NULL""",
        (user_id,),
    )
