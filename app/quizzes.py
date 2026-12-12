"""Quiz objects: validation, question selection and export.

Pure functions plus small cursor helpers. The quiz row owns its configuration and the
quiz_questions table owns which questions belong to it, so a question can live in several
quizzes without being duplicated.
"""

import json
import random
from datetime import datetime

from app.admin_content import MAX_OPTION_TEXT, SLUG_RE, slugify

MAX_QUIZ_TITLE = 160
MAX_QUIZ_DESCRIPTION = 1000
MIN_QUESTIONS_PER_QUIZ = 1
MAX_QUESTIONS_PER_QUIZ = 10

STATUSES = ("draft", "published", "archived")
DIFFICULTIES = ("beginner", "intermediate", "advanced")

QUIZ_EXPORT_FORMAT = "securelearn-quiz"
QUIZ_EXPORT_VERSION = 1


def _flag_value(value):
    return str(value or "").strip().lower() in ("1", "true", "on", "yes")


def _flag(form, key):
    """Read a checkbox the way a browser actually posts it.

    Every checkbox in the admin forms is preceded by a hidden input with value "0", so a
    checked box arrives as ["0", "1"]. `form.get()` returns the first value, which made a
    checked setting read as false; `getlist()` keeps both and any truthy value wins.
    """
    if hasattr(form, "getlist"):
        return any(_flag_value(value) for value in form.getlist(key))
    return _flag_value(form.get(key))


def _flag_true_by_default(form, key):
    """False only when the form explicitly said so; a field the form never sent is unchanged."""
    if hasattr(form, "getlist"):
        values = form.getlist(key)
        if not values:
            return True
        return any(_flag_value(value) for value in values)
    return True if form.get(key) is None else _flag_value(form.get(key))


def _int_or_none(value):
    text = str(value if value is not None else "").strip()
    if not text:
        return None
    if text.lstrip("-").isdigit():
        return int(text)
    return None


def normalize_quiz_form(form, valid_category_ids):
    """Validate the quiz form. Returns (data, errors)."""
    errors = []
    title = str(form.get("title") or "").strip()
    if not title:
        errors.append("Title is required.")
    elif len(title) > MAX_QUIZ_TITLE:
        errors.append(f"Title must be {MAX_QUIZ_TITLE} characters or fewer.")

    slug_input = str(form.get("slug") or "").strip().lower()
    slug = slug_input or slugify(title)
    if not slug or not SLUG_RE.fullmatch(slug):
        errors.append(
            "Slug must be lowercase letters, numbers and single hyphens, for example phishing-basics."
        )

    description = str(form.get("description") or "").strip()
    if len(description) > MAX_QUIZ_DESCRIPTION:
        errors.append(
            f"Description must be {MAX_QUIZ_DESCRIPTION} characters or fewer."
        )

    category_id = _int_or_none(form.get("category_id"))
    if category_id is not None and category_id not in valid_category_ids:
        errors.append("Choose an existing category, or leave it empty.")

    difficulty = str(form.get("difficulty") or "").strip().lower()
    if difficulty not in DIFFICULTIES:
        errors.append("Choose a difficulty.")

    status = str(form.get("status") or "").strip().lower()
    if status not in STATUSES:
        errors.append("Choose a status.")

    sort_order = _int_or_none(form.get("sort_order"))
    if sort_order is None:
        sort_order = 0
    if not 0 <= sort_order <= 10000:
        errors.append("Display order must be between 0 and 10000.")

    per_quiz = _int_or_none(form.get("questions_per_quiz"))
    if (
        per_quiz is None
        or not MIN_QUESTIONS_PER_QUIZ <= per_quiz <= MAX_QUESTIONS_PER_QUIZ
    ):
        errors.append(
            f"Questions per quiz must be a whole number between {MIN_QUESTIONS_PER_QUIZ} "
            f"and {MAX_QUESTIONS_PER_QUIZ}."
        )

    time_limit = _int_or_none(form.get("time_limit_minutes"))
    if time_limit is not None and not 1 <= time_limit <= 600:
        errors.append(
            "The time limit must be between 1 and 600 minutes, or empty for no limit."
        )
    passing_score = _int_or_none(form.get("passing_score"))
    if passing_score is None:
        passing_score = 70
    if not 0 <= passing_score <= 100:
        errors.append("The pass mark must be between 0 and 100 percent, or empty.")
    max_attempts = _int_or_none(form.get("max_attempts"))
    if max_attempts is not None and not 1 <= max_attempts <= 100:
        errors.append(
            "Attempts allowed must be between 1 and 100, or empty for no limit."
        )

    window = {}
    for field, label in (
        ("available_from", "opens at"),
        ("available_until", "closes at"),
    ):
        raw = str(form.get(field) or "").strip()
        if not raw:
            window[field] = None
            continue
        try:
            window[field] = datetime.strptime(raw, "%Y-%m-%d %H:%M")
        except ValueError:
            errors.append(f"The date the quiz {label} must look like 2026-12-01 09:00.")
            window[field] = None
    if (
        window.get("available_from")
        and window.get("available_until")
        and window["available_until"] <= window["available_from"]
    ):
        errors.append("The quiz must close after it opens.")

    mode = str(form.get("mode") or "practice").strip().lower()
    if mode not in ("practice", "exam"):
        errors.append("Choose practice or exam mode.")

    return {
        "title": title,
        "slug": slug,
        "description": description,
        "category_id": category_id,
        "difficulty": difficulty,
        "status": status,
        "sort_order": sort_order,
        "questions_per_quiz": per_quiz,
        "random_selection": _flag(form, "random_selection"),
        "shuffle_questions": _flag(form, "shuffle_questions"),
        "shuffle_answers": _flag(form, "shuffle_answers"),
        "time_limit_minutes": time_limit,
        "passing_score": passing_score,
        "max_attempts": max_attempts,
        "available_from": window["available_from"],
        "available_until": window["available_until"],
        "mode": mode,
        "is_public": False,
        # A field the form never sent keeps the old behaviour: retakes and full review on.
        "allow_retakes": _flag_true_by_default(form, "allow_retakes"),
        "show_correct_answers": _flag_true_by_default(form, "show_correct_answers"),
        "show_explanations": _flag_true_by_default(form, "show_explanations"),
        "enable_review": _flag_true_by_default(form, "enable_review"),
    }, errors


def fetch_published_quizzes(cursor):
    cursor.execute("""SELECT z.id, z.slug, z.title, z.description, z.difficulty, z.is_public,
        z.questions_per_quiz, z.time_limit_minutes, z.passing_score, z.max_attempts,
        z.available_from, z.available_until, z.mode, z.allow_retakes, z.show_correct_answers,
        z.show_explanations, z.enable_review, z.category_id, c.name AS category_name,
        (SELECT COUNT(*)::int FROM quiz_questions qq WHERE qq.quiz_id = z.id) AS question_count
        FROM quizzes z JOIN categories c ON c.id = z.category_id
        WHERE z.status = 'published' AND c.is_active=TRUE
          AND EXISTS (SELECT 1 FROM quiz_questions qq JOIN questions q ON q.id=qq.question_id
                      WHERE qq.quiz_id=z.id AND q.is_active=TRUE)
        ORDER BY c.name,z.sort_order,z.title""")
    return cursor.fetchall()


def fetch_quiz_questions(cursor, quiz_id):
    cursor.execute(
        """SELECT q.id, q.question_text, q.options, q.correct_option, q.correct_options,
        q.accepted_answers, q.match_pairs, q.correct_order,
        q.explanation, q.question_type, q.scenario_context, q.category_id, q.points, q.difficulty,
        c.name AS category_name, qq.position
        FROM quiz_questions qq
        JOIN questions q ON q.id = qq.question_id
        LEFT JOIN categories c ON c.id = q.category_id
        WHERE qq.quiz_id = %s AND q.is_active = TRUE
        ORDER BY qq.position, q.id""",
        (quiz_id,),
    )
    return cursor.fetchall()


def find_quiz_for_slug(cursor, slug):
    """Resolve a published quiz by its own slug, then by a category slug.

    The second lookup keeps every existing `/quiz?category=<slug>` link working.
    """
    cursor.execute(
        """SELECT id, slug, title, description, difficulty, status, is_public,
        questions_per_quiz, random_selection, shuffle_questions, shuffle_answers,
        time_limit_minutes, passing_score, max_attempts, available_from, available_until,
        mode, allow_retakes, show_correct_answers, show_explanations, enable_review,
        category_id FROM quizzes WHERE slug = %s AND status = 'published'
        AND category_id IS NOT NULL
        AND EXISTS (SELECT 1 FROM categories c WHERE c.id=quizzes.category_id AND c.is_active=TRUE)""",
        (slug,),
    )
    quiz = cursor.fetchone()
    if quiz is not None:
        return quiz
    cursor.execute(
        """SELECT z.id, z.slug, z.title, z.description, z.difficulty, z.status, z.is_public,
        z.questions_per_quiz, z.random_selection, z.shuffle_questions, z.shuffle_answers,
        z.time_limit_minutes, z.passing_score, z.max_attempts, z.available_from, z.available_until,
        z.mode, z.allow_retakes, z.show_correct_answers, z.show_explanations, z.enable_review,
        z.category_id
        FROM quizzes z JOIN categories c ON c.id = z.category_id
        WHERE c.slug = %s AND c.is_active=TRUE AND z.status = 'published'
        ORDER BY z.sort_order,z.id LIMIT 1""",
        (slug,),
    )
    return cursor.fetchone()


def _as_question(row):
    options = row["options"]
    if isinstance(options, str):
        options = json.loads(options)
    return {
        "id": row["id"],
        "question_text": row["question_text"],
        "options": list(options),
        "correct_option": row["correct_option"],
        "correct_options": list(row.get("correct_options") or [])
        or (
            []
            if row["question_type"] in ("fill_in", "short_answer", "matching")
            else [row["correct_option"]]
        ),
        "accepted_answers": list(row.get("accepted_answers") or []),
        "match_pairs": list(row.get("match_pairs") or []),
        "correct_order": list(row.get("correct_order") or []),
        "explanation": row["explanation"],
        "question_type": row["question_type"],
        "scenario_context": row["scenario_context"],
        "category_id": row["category_id"],
        "category_name": row["category_name"] or "Uncategorized",
        "points": row.get("points", 1) or 1,
        "difficulty": row.get("difficulty", "beginner"),
    }


def availability_problem(quiz, now):
    """Return a message when the quiz is outside its availability window."""
    start, end = quiz.get("available_from"), quiz.get("available_until")
    if start and now < start:
        return f"This quiz opens on {start:%Y-%m-%d %H:%M}."
    if end and now > end:
        return f"This quiz closed on {end:%Y-%m-%d %H:%M}."
    return None


def attempts_used(cursor, quiz_id, user_id):
    cursor.execute(
        """SELECT COUNT(*)::int AS used FROM quiz_results
        WHERE quiz_id = %s AND user_id = %s""",
        (quiz_id, user_id),
    )
    return cursor.fetchone()["used"]


def build_quiz_snapshot(rows, quiz, rng=None):
    """Turn quiz rows into the snapshot the quiz page renders and submits.

    Applies the quiz's own rules: question count, random selection, question shuffle and
    answer shuffle (the correct index is remapped when options move).
    """
    rng = rng or random
    questions = [_as_question(row) for row in rows]
    limit = int(quiz["questions_per_quiz"] or MAX_QUESTIONS_PER_QUIZ)
    limit = max(MIN_QUESTIONS_PER_QUIZ, min(MAX_QUESTIONS_PER_QUIZ, limit))

    if quiz.get("random_selection") and len(questions) > limit:
        picked = rng.sample(range(len(questions)), limit)
        questions = [questions[index] for index in sorted(picked)]
    else:
        questions = questions[:limit]

    if quiz.get("shuffle_questions") and len(questions) > 1:
        rng.shuffle(questions)

    for question in questions:
        # Text answers, pairs and sequence items are always presented out of order; the
        # mapping back to the correct answer travels inside the signed snapshot.
        if question["question_type"] == "matching" and question["match_pairs"]:
            rights = [pair["right"] for pair in question["match_pairs"]]
            order = list(range(len(rights)))
            rng.shuffle(order)
            question["right_options"] = [rights[index] for index in order]
            question["correct_right"] = [
                order.index(index) for index in range(len(rights))
            ]
        elif question["question_type"] == "ordering" and question["options"]:
            order = list(range(len(question["options"])))
            rng.shuffle(order)
            question["display_order"] = order

    if quiz.get("shuffle_answers"):
        for question in questions:
            if not question["options"]:
                # Text and matching questions have no option list to shuffle.
                continue
            order = list(range(len(question["options"])))
            rng.shuffle(order)
            question["options"] = [question["options"][index] for index in order]
            # `order[new_index] = old_index`, so the inverse maps an old index to its new place.
            # Every correct answer must move with its option, not just the first one: a
            # multi-select question has several and they used to keep their old positions.
            inverse = {
                old_index: new_index for new_index, old_index in enumerate(order)
            }
            question["correct_option"] = inverse[question["correct_option"]]
            question["correct_options"] = [
                inverse[index] for index in question.get("correct_options") or []
            ]
            question["correct_order"] = [
                inverse[index] for index in question.get("correct_order") or []
            ]

    return questions


def export_quiz_payload(quiz, rows):
    """A single quiz with its questions, in the same question shape as the content file."""
    questions = []
    for row in rows:
        options = row["options"]
        if isinstance(options, str):
            options = json.loads(options)
        questions.append(
            {
                "id": row["id"],
                "category": row["category_name"] or "Uncategorized",
                "question": row["question_text"],
                "options": list(options),
                "correct_index": row["correct_option"],
                "correct_indexes": list(row.get("correct_options") or []),
                "accepted_answers": list(row.get("accepted_answers") or []),
                "match_pairs": list(row.get("match_pairs") or []),
                "correct_order": list(row.get("correct_order") or []),
                "explanation": row["explanation"],
                "question_type": row["question_type"],
                "scenario_context": row["scenario_context"],
                "difficulty": row.get("difficulty"),
                "points": row.get("points"),
                "position": row["position"],
            }
        )
    return {
        "format": QUIZ_EXPORT_FORMAT,
        "formatVersion": QUIZ_EXPORT_VERSION,
        "quiz": {
            "slug": quiz["slug"],
            "title": quiz["title"],
            "description": quiz["description"],
            "difficulty": quiz["difficulty"],
            "status": quiz["status"],
            "questions_per_quiz": quiz["questions_per_quiz"],
            "random_selection": bool(quiz["random_selection"]),
            "shuffle_questions": bool(quiz["shuffle_questions"]),
            "shuffle_answers": bool(quiz["shuffle_answers"]),
            "is_public": bool(quiz.get("is_public")),
            "time_limit_minutes": quiz.get("time_limit_minutes"),
            "passing_score": quiz.get("passing_score"),
            "max_attempts": quiz.get("max_attempts"),
            "available_from": quiz["available_from"].isoformat(
                sep=" ", timespec="minutes"
            )
            if quiz.get("available_from")
            else None,
            "available_until": quiz["available_until"].isoformat(
                sep=" ", timespec="minutes"
            )
            if quiz.get("available_until")
            else None,
            "mode": quiz.get("mode"),
            "allow_retakes": quiz.get("allow_retakes"),
            "show_correct_answers": quiz.get("show_correct_answers"),
            "show_explanations": quiz.get("show_explanations"),
            "enable_review": quiz.get("enable_review"),
            "category": quiz.get("category_name"),
        },
        "questions": questions,
    }


def option_limits():
    return MAX_OPTION_TEXT
