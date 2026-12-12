"""Version history for questions: keep the previous state of every edit."""

import json

from flask import g


def _user():
    user = getattr(g, "user", None)
    return (user["id"], user["username"]) if user else (None, None)


def capture(cursor, question_id, note=""):
    """Store the current row before it is changed. Returns the new version number."""
    cursor.execute(
        """SELECT id, category_id, question_text, options, correct_option, correct_options,
        accepted_answers, match_pairs, correct_order, explanation, question_type, scenario_context,
        is_active, difficulty, points, topic
        FROM questions WHERE id = %s""",
        (question_id,),
    )
    row = cursor.fetchone()
    if row is None:
        return None
    cursor.execute(
        "SELECT COALESCE(MAX(version), 0) + 1 AS next FROM question_versions WHERE question_id = %s",
        (question_id,),
    )
    version = cursor.fetchone()["next"]
    user_id, username = _user()
    cursor.execute(
        """INSERT INTO question_versions
        (question_id, version, created_by, username, snapshot, note)
        VALUES (%s, %s, %s, %s, %s::jsonb, %s)""",
        (
            question_id,
            version,
            user_id,
            username,
            json.dumps(row, default=str),
            note[:200],
        ),
    )
    return version


def history(cursor, question_id, limit=50):
    cursor.execute(
        """SELECT id, version, created_at, username, note FROM question_versions
        WHERE question_id = %s ORDER BY version DESC LIMIT %s""",
        (question_id, limit),
    )
    return cursor.fetchall()


def get(cursor, question_id, version):
    cursor.execute(
        """SELECT id, version, created_at, username, note, snapshot FROM question_versions
        WHERE question_id = %s AND version = %s""",
        (question_id, version),
    )
    return cursor.fetchone()


def restore(cursor, question_id, version):
    """Write a stored snapshot back onto the question. Returns True when it was applied."""
    stored = get(cursor, question_id, version)
    if stored is None:
        return False
    snapshot = stored["snapshot"]
    if isinstance(snapshot, str):
        snapshot = json.loads(snapshot)
    cursor.execute(
        """UPDATE questions SET category_id=%s, question_text=%s, options=%s::jsonb,
        correct_option=%s, correct_options=%s, accepted_answers=%s, match_pairs=%s::jsonb,
        correct_order=%s, explanation=%s, question_type=%s, scenario_context=%s, is_active=%s,
        difficulty=%s, points=%s, topic=%s WHERE id=%s""",
        (
            snapshot["category_id"],
            snapshot["question_text"],
            json.dumps(snapshot["options"]),
            snapshot["correct_option"],
            snapshot.get("correct_options"),
            snapshot.get("accepted_answers"),
            json.dumps(snapshot["match_pairs"])
            if snapshot.get("match_pairs")
            else None,
            snapshot.get("correct_order"),
            snapshot["explanation"],
            snapshot["question_type"],
            snapshot.get("scenario_context"),
            snapshot["is_active"],
            snapshot.get("difficulty"),
            snapshot.get("points"),
            snapshot.get("topic"),
            question_id,
        ),
    )
    return True
