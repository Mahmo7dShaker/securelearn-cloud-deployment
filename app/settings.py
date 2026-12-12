"""Quiz settings stored in the additive app_settings table.

One row per setting: key text, JSONB value. Defaults live here so a fresh
database and a migrated database behave the same way.
"""

import json

QUESTIONS_PER_QUIZ_KEY = "quiz_questions_per_quiz"

DEFAULT_QUESTIONS_PER_QUIZ = 10
MIN_QUESTIONS_PER_QUIZ = 1
MAX_QUESTIONS_PER_QUIZ = 10


def coerce_int(value, default=None):
    """Return an int for a JSON scalar, or the default when it is not a number."""
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if text.lstrip("-").isdigit():
            return int(text)
    return default


def clamp_questions_per_quiz(value):
    number = coerce_int(value, DEFAULT_QUESTIONS_PER_QUIZ)
    if number is None:
        number = DEFAULT_QUESTIONS_PER_QUIZ
    return max(MIN_QUESTIONS_PER_QUIZ, min(MAX_QUESTIONS_PER_QUIZ, number))


def read_settings(cursor):
    """Return every stored setting as a plain dict."""
    cursor.execute("SELECT key, value FROM app_settings")
    rows = cursor.fetchall() or []
    values = {}
    for row in rows:
        if isinstance(row, dict):
            values[row["key"]] = row["value"]
        else:
            values[row[0]] = row[1]
    return values


def questions_per_quiz(cursor):
    """Return the configured number of questions per quiz, clamped to 1..10."""
    cursor.execute(
        "SELECT value FROM app_settings WHERE key=%s", (QUESTIONS_PER_QUIZ_KEY,)
    )
    row = cursor.fetchone()
    if row is None:
        return DEFAULT_QUESTIONS_PER_QUIZ
    value = row["value"] if isinstance(row, dict) else row[0]
    return clamp_questions_per_quiz(value)


def save_questions_per_quiz(cursor, value):
    """Upsert the per-quiz question count and return the stored value."""
    number = clamp_questions_per_quiz(value)
    cursor.execute(
        """INSERT INTO app_settings (key, value, updated_at)
           VALUES (%s, %s::jsonb, CURRENT_TIMESTAMP)
           ON CONFLICT (key) DO UPDATE
           SET value = EXCLUDED.value, updated_at = CURRENT_TIMESTAMP""",
        (QUESTIONS_PER_QUIZ_KEY, json.dumps(number)),
    )
    return number
