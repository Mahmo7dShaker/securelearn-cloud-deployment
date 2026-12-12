"""Content backup and restore.

A backup is a JSON document holding every piece of managed content: categories,
questions, academy modules, quizzes, quiz membership and settings. Backups live in the
`content_backups` table so they travel with the application, and can be downloaded as JSON.

Restore is deliberately conservative: it inserts what is missing, updates what the backup
describes, and never deletes questions, categories or modules. Quiz membership is the one
thing that is reconciled, because a quiz restored from a backup must end up with the
questions the backup lists. Every restore first takes a `pre_restore` backup of the current
content, so a bad restore can be undone.
"""

import json
from datetime import UTC, datetime

from app import admin_content

BACKUP_FORMAT = "securelearn-backup"
BACKUP_FORMAT_VERSION = 2
DEFAULT_RETENTION = 20
REASONS = ("manual", "pre_restore", "pre_import", "pre_migration")
REASON_LABELS = {
    "manual": "Manual backup",
    "pre_restore": "Before restore",
    "pre_import": "Before import",
    "pre_migration": "Before migration",
}


def _iso_now():
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def build_payload(cursor):
    """Read all managed content into one JSON-ready document."""
    payload = {
        "format": BACKUP_FORMAT,
        "formatVersion": BACKUP_FORMAT_VERSION,
        "createdAt": _iso_now(),
        "categories": [],
        "questions": [],
        "modules": [],
        "quizzes": [],
        "quizQuestions": [],
        "settings": {},
    }

    cursor.execute(
        "SELECT id, name, slug, description, is_active FROM categories ORDER BY id"
    )
    for row in cursor.fetchall():
        payload["categories"].append(
            {
                "id": row["id"],
                "name": row["name"],
                "slug": row["slug"],
                "description": row["description"],
                "isActive": bool(row["is_active"]),
            }
        )

    cursor.execute("""SELECT q.id, c.slug AS category_slug, q.question_text, q.options,
        q.correct_option, q.correct_options, q.accepted_answers, q.match_pairs, q.correct_order,
        q.explanation, q.question_type, q.scenario_context, q.is_active,
        q.difficulty, q.points, q.topic,
        COALESCE((SELECT array_agg(t.name ORDER BY t.name) FROM question_tags qt
                  JOIN tags t ON t.id = qt.tag_id WHERE qt.question_id = q.id), '{}') AS tags
        FROM questions q LEFT JOIN categories c ON c.id = q.category_id
        ORDER BY q.id""")
    for row in cursor.fetchall():
        options = row["options"]
        if isinstance(options, str):
            options = json.loads(options)
        payload["questions"].append(
            {
                "id": row["id"],
                "categorySlug": row["category_slug"],
                "question": row["question_text"],
                "options": list(options),
                "correctIndex": row["correct_option"],
                "correctIndexes": list(row["correct_options"] or []),
                "acceptedAnswers": list(row["accepted_answers"] or []),
                "matchPairs": list(row["match_pairs"] or []),
                "correctOrder": list(row["correct_order"] or []),
                "explanation": row["explanation"],
                "questionType": row["question_type"],
                "scenarioContext": row["scenario_context"],
                "isActive": bool(row["is_active"]),
                "difficulty": row["difficulty"],
                "points": row["points"],
                "topic": row["topic"],
                "tags": list(row["tags"] or []),
            }
        )

    cursor.execute("""SELECT id, title, category, summary, content_json, is_active
        FROM awareness_modules ORDER BY id""")
    for row in cursor.fetchall():
        content = row["content_json"]
        if isinstance(content, str):
            content = json.loads(content)
        payload["modules"].append(
            {
                "id": row["id"],
                "title": row["title"],
                "category": row["category"],
                "summary": row["summary"],
                "content": content,
                "isActive": bool(row["is_active"]),
            }
        )

    cursor.execute("""SELECT z.id, z.slug, z.title, z.description, c.slug AS category_slug,
        z.difficulty, z.status, z.questions_per_quiz, z.random_selection,
        z.shuffle_questions, z.shuffle_answers, z.is_public, z.time_limit_minutes,
        z.passing_score, z.max_attempts, z.available_from, z.available_until, z.mode,
        z.allow_retakes, z.show_correct_answers, z.show_explanations, z.enable_review
        FROM quizzes z LEFT JOIN categories c ON c.id = z.category_id ORDER BY z.id""")
    for row in cursor.fetchall():
        payload["quizzes"].append(
            {
                "id": row["id"],
                "slug": row["slug"],
                "title": row["title"],
                "description": row["description"],
                "categorySlug": row["category_slug"],
                "difficulty": row["difficulty"],
                "status": row["status"],
                "questionsPerQuiz": row["questions_per_quiz"],
                "randomSelection": bool(row["random_selection"]),
                "shuffleQuestions": bool(row["shuffle_questions"]),
                "shuffleAnswers": bool(row["shuffle_answers"]),
                "isPublic": bool(row["is_public"]),
                "timeLimitMinutes": row["time_limit_minutes"],
                "passingScore": row["passing_score"],
                "maxAttempts": row["max_attempts"],
                "availableFrom": row["available_from"].isoformat(
                    sep=" ", timespec="minutes"
                )
                if row["available_from"]
                else None,
                "availableUntil": row["available_until"].isoformat(
                    sep=" ", timespec="minutes"
                )
                if row["available_until"]
                else None,
                "mode": row["mode"],
                "allowRetakes": bool(row["allow_retakes"]),
                "showCorrectAnswers": bool(row["show_correct_answers"]),
                "showExplanations": bool(row["show_explanations"]),
                "enableReview": bool(row["enable_review"]),
            }
        )

    cursor.execute("""SELECT z.slug AS quiz_slug, qq.question_id, qq.position
        FROM quiz_questions qq JOIN quizzes z ON z.id = qq.quiz_id
        ORDER BY z.slug, qq.position""")
    for row in cursor.fetchall():
        payload["quizQuestions"].append(
            {
                "quizSlug": row["quiz_slug"],
                "questionId": row["question_id"],
                "position": row["position"],
            }
        )

    cursor.execute("SELECT key, value FROM app_settings")
    for row in cursor.fetchall():
        payload["settings"][row["key"]] = row["value"]

    return payload


def _require(condition, message, errors):
    if not condition:
        errors.append(message)
    return condition


def validate_payload(data):
    """Check a backup document. Returns (payload, errors) and never mutates the input."""
    errors = []
    if not isinstance(data, dict):
        return None, ["A backup must be a JSON object."]
    if data.get("format") != BACKUP_FORMAT:
        return None, [f"Not a SecureLearn backup (expected format '{BACKUP_FORMAT}')."]
    if data.get("formatVersion") not in (1, 2, None):
        errors.append("Unsupported backup format version.")

    for key in ("categories", "questions", "modules", "quizzes", "quizQuestions"):
        if not isinstance(data.get(key, []), list):
            errors.append(f"'{key}' must be a list.")
    if not isinstance(data.get("settings", {}), dict):
        errors.append("'settings' must be an object.")
    if errors:
        return None, errors

    categories = []
    for index, row in enumerate(data.get("categories", [])):
        position = index + 1
        if not isinstance(row, dict):
            errors.append(f"Category {position}: must be an object.")
            continue
        name = str(row.get("name") or "").strip()
        slug = str(row.get("slug") or "").strip().lower()
        if not name or not slug:
            errors.append(f"Category {position}: name and slug are required.")
            continue
        categories.append(
            {
                "name": name[: admin_content.MAX_CATEGORY_NAME],
                "slug": slug[: admin_content.MAX_CATEGORY_SLUG],
                "description": str(row.get("description") or "").strip(),
                "is_active": bool(row.get("isActive", True)),
            }
        )

    questions = []
    for index, row in enumerate(data.get("questions", [])):
        position = index + 1
        record, record_errors = (
            admin_content.normalize_question_record(
                {
                    "id": row.get("id"),
                    "category": row.get("categorySlug") or "",
                    "question": row.get("question"),
                    "options": row.get("options"),
                    "correct_index": row.get("correctIndex"),
                    "explanation": row.get("explanation"),
                    "question_type": row.get("questionType", "mcq"),
                    "scenario_context": row.get("scenarioContext"),
                    "difficulty": row.get("difficulty", "beginner"),
                    "points": row.get("points", 1),
                    "topic": row.get("topic"),
                    "tags": row.get("tags"),
                    "correct_indexes": row.get("correctIndexes"),
                    "accepted_answers": row.get("acceptedAnswers"),
                    "match_pairs": row.get("matchPairs"),
                    "correct_order": row.get("correctOrder"),
                },
                index,
            )
            if isinstance(row, dict)
            else (None, [f"Question {position}: must be an object."])
        )
        if record_errors:
            errors.extend(
                f"Question {position}: {message.split(': ', 1)[-1]}"
                for message in record_errors
            )
            continue
        record["is_active"] = bool(row.get("isActive", True))
        questions.append(record)

    modules = []
    for index, row in enumerate(data.get("modules", [])):
        position = index + 1
        if not isinstance(row, dict) or not isinstance(row.get("content"), dict):
            errors.append(f"Module {position}: needs a title and a content object.")
            continue
        content = row["content"]
        title = str(row.get("title") or content.get("title") or "").strip()
        category = str(row.get("category") or content.get("category") or "").strip()
        if not title or not category:
            errors.append(f"Module {position}: title and category are required.")
            continue
        modules.append(
            {
                "id": row.get("id"),
                "title": title[: admin_content.MAX_MODULE_TITLE],
                "category": category[: admin_content.MAX_CATEGORY_NAME],
                "summary": str(
                    row.get("summary") or content.get("summary") or ""
                ).strip(),
                "content": content,
                "is_active": bool(row.get("isActive", True)),
            }
        )

    quizzes = []
    for index, row in enumerate(data.get("quizzes", [])):
        position = index + 1
        if not isinstance(row, dict):
            errors.append(f"Quiz {position}: must be an object.")
            continue
        slug = str(row.get("slug") or "").strip().lower()
        title = str(row.get("title") or "").strip()
        if not slug or not title:
            errors.append(f"Quiz {position}: slug and title are required.")
            continue
        status = str(row.get("status") or "draft").strip().lower()
        if status not in ("draft", "published", "archived"):
            errors.append(f"Quiz {position}: unknown status '{status}'.")
            continue
        per_quiz = row.get("questionsPerQuiz", 10)
        if type(per_quiz) is not int or not 1 <= per_quiz <= 10:
            errors.append(
                f"Quiz {position}: 'questionsPerQuiz' must be a whole number 1-10."
            )
            continue
        settings_row = {
            "slug": slug[:80],
            "title": title[:160],
            "description": str(row.get("description") or "").strip(),
            "category_slug": (
                str(row.get("categorySlug") or "").strip().lower() or None
            ),
            "difficulty": str(row.get("difficulty") or "beginner").strip().lower(),
            "status": status,
            "questions_per_quiz": per_quiz,
        }
        # Booleans are read strictly: a string such as "false" must never become True.
        for key, field, default in (
            ("random_selection", "randomSelection", False),
            ("shuffle_questions", "shuffleQuestions", False),
            ("shuffle_answers", "shuffleAnswers", False),
            ("is_public", "isPublic", False),
            ("allow_retakes", "allowRetakes", True),
            ("show_correct_answers", "showCorrectAnswers", True),
            ("show_explanations", "showExplanations", True),
            ("enable_review", "enableReview", True),
        ):
            value = row.get(field, default)
            if not isinstance(value, bool):
                errors.append(f"Quiz {position}: '{field}' must be true or false.")
                value = default
            settings_row[key] = value
        for key, field, low, high in (
            ("time_limit_minutes", "timeLimitMinutes", 1, 600),
            ("passing_score", "passingScore", 0, 100),
            ("max_attempts", "maxAttempts", 1, 100),
        ):
            value = row.get(field)
            if value is None:
                settings_row[key] = None
            elif type(value) is not int or not low <= value <= high:
                errors.append(
                    f"Quiz {position}: '{field}' must be a whole number {low}-{high} or null."
                )
                settings_row[key] = None
            else:
                settings_row[key] = value
        for key, field in (
            ("available_from", "availableFrom"),
            ("available_until", "availableUntil"),
        ):
            value = row.get(field)
            settings_row[key] = None
            if value in (None, ""):
                continue
            try:
                settings_row[key] = datetime.strptime(str(value)[:16], "%Y-%m-%d %H:%M")
            except ValueError:
                errors.append(
                    f"Quiz {position}: '{field}' must look like 2026-12-01 09:00."
                )
        mode = str(row.get("mode") or "practice").strip().lower()
        if mode not in ("practice", "exam"):
            errors.append(f"Quiz {position}: 'mode' must be practice or exam.")
            mode = "practice"
        settings_row["mode"] = mode
        quizzes.append(settings_row)

    links = []
    for index, row in enumerate(data.get("quizQuestions", [])):
        if not isinstance(row, dict):
            errors.append(f"Quiz link {index + 1}: must be an object.")
            continue
        quiz_slug = str(row.get("quizSlug") or "").strip().lower()
        question_id = row.get("questionId")
        if not quiz_slug or type(question_id) is not int or question_id <= 0:
            errors.append(
                f"Quiz link {index + 1}: quizSlug and a positive questionId are required."
            )
            continue
        links.append(
            {
                "quiz_slug": quiz_slug,
                "question_id": question_id,
                "position": int(row.get("position") or 0),
            }
        )

    settings = {}
    for key, value in (data.get("settings") or {}).items():
        if isinstance(key, str) and key and isinstance(value, (int, float, str, bool)):
            settings[key[:60]] = value

    if errors:
        return None, errors
    return {
        "createdAt": data.get("createdAt"),
        "categories": categories,
        "questions": questions,
        "modules": modules,
        "quizzes": quizzes,
        "quizQuestions": links,
        "settings": settings,
    }, []


def _restore_tags(cursor, question_id, tags):
    cursor.execute("DELETE FROM question_tags WHERE question_id=%s", (question_id,))
    for name in tags:
        slug = str(name).strip().lower().replace(" ", "-")[:40]
        if not slug:
            continue
        cursor.execute(
            """INSERT INTO tags (name, slug) VALUES (%s, %s)
            ON CONFLICT (slug) DO UPDATE SET name = tags.name RETURNING id""",
            (str(name)[:40], slug),
        )
        cursor.execute(
            """INSERT INTO question_tags (question_id, tag_id) VALUES (%s, %s)
            ON CONFLICT DO NOTHING""",
            (question_id, cursor.fetchone()["id"]),
        )


def restore_payload(cursor, payload):
    """Apply a validated backup. Never deletes questions, categories or modules."""
    summary = {
        "categories_inserted": 0,
        "categories_updated": 0,
        "questions_inserted": 0,
        "questions_updated": 0,
        "modules_inserted": 0,
        "modules_updated": 0,
        "quizzes_inserted": 0,
        "quizzes_updated": 0,
        "links_added": 0,
        "links_removed": 0,
        "settings_updated": 0,
    }

    category_ids = {}
    for category in payload["categories"]:
        cursor.execute("SELECT id FROM categories WHERE slug = %s", (category["slug"],))
        row = cursor.fetchone()
        if row is None:
            cursor.execute(
                """INSERT INTO categories (name, slug, description, is_active)
                VALUES (%s, %s, %s, %s) RETURNING id""",
                (
                    category["name"],
                    category["slug"],
                    category["description"],
                    category["is_active"],
                ),
            )
            category_ids[category["slug"]] = cursor.fetchone()["id"]
            summary["categories_inserted"] += 1
        else:
            cursor.execute(
                """UPDATE categories SET name=%s, description=%s, is_active=%s
                WHERE id=%s""",
                (
                    category["name"],
                    category["description"],
                    category["is_active"],
                    row["id"],
                ),
            )
            category_ids[category["slug"]] = row["id"]
            summary["categories_updated"] += 1

    for question in payload["questions"]:
        category_id = category_ids.get(
            question["category"].lower()
        ) or category_ids.get(admin_content.slugify(question["category"]))
        if category_id is None:
            cursor.execute(
                """INSERT INTO categories (name, slug, description, is_active)
                VALUES (%s, %s, %s, TRUE) RETURNING id""",
                (
                    question["category"],
                    admin_content.slugify(question["category"]),
                    f"Cybersecurity awareness: {question['category']}.",
                ),
            )
            category_id = cursor.fetchone()["id"]
            category_ids[admin_content.slugify(question["category"])] = category_id
            summary["categories_inserted"] += 1

        target = None
        if question["id"] is not None:
            cursor.execute("SELECT id FROM questions WHERE id=%s", (question["id"],))
            target = cursor.fetchone()
        if target is None:
            cursor.execute(
                """SELECT id FROM questions WHERE category_id=%s
                AND lower(question_text)=lower(%s) ORDER BY id LIMIT 1""",
                (category_id, question["question_text"]),
            )
            target = cursor.fetchone()

        correct_options = question.get("correct_options") or [
            question["correct_option"]
        ]
        accepted = question.get("accepted_answers") or None
        pairs = question.get("match_pairs") or None
        order = question.get("correct_order") or None
        values = (
            category_id,
            question["question_text"],
            json.dumps(question["options"]),
            question["correct_option"],
            correct_options,
            accepted,
            json.dumps(pairs) if pairs else None,
            order,
            question["explanation"],
            question["question_type"],
            question["scenario_context"],
            question["is_active"],
            question.get("difficulty", "beginner"),
            question.get("points", 1),
            question.get("topic"),
        )
        if target is None:
            cursor.execute(
                """INSERT INTO questions (category_id, question_text, options,
                correct_option, correct_options, accepted_answers, match_pairs, correct_order,
                explanation, question_type, scenario_context, is_active,
                difficulty, points, topic)
                VALUES (%s, %s, %s::jsonb, %s, %s, %s, %s::jsonb, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id""",
                values,
            )
            new_question_id = cursor.fetchone()["id"]
            summary["questions_inserted"] += 1
        else:
            # A backup taken before format 2 has no advanced answer fields. Those columns are
            # left exactly as they are instead of being overwritten with an empty value, so an
            # old backup can never silently downgrade a multi-select, matching or text question.
            cursor.execute(
                """UPDATE questions SET category_id=%s, question_text=%s,
                options=%s::jsonb, correct_option=%s,
                correct_options=COALESCE(%s, correct_options),
                accepted_answers=COALESCE(%s, accepted_answers),
                match_pairs=COALESCE(%s::jsonb, match_pairs),
                correct_order=COALESCE(%s, correct_order),
                explanation=%s, question_type=%s,
                scenario_context=%s, is_active=%s, difficulty=%s, points=%s, topic=%s
                WHERE id=%s""",
                (*values, target["id"]),
            )
            new_question_id = target["id"]
            summary["questions_updated"] += 1
        _restore_tags(cursor, new_question_id, question.get("tags") or [])

    for module in payload["modules"]:
        existing = None
        if module["id"] is not None:
            cursor.execute(
                "SELECT id FROM awareness_modules WHERE id=%s", (module["id"],)
            )
            existing = cursor.fetchone()
        if existing is None:
            if module["id"] is None:
                cursor.execute(
                    "SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM awareness_modules"
                )
                module["id"] = cursor.fetchone()["next_id"]
            cursor.execute(
                """INSERT INTO awareness_modules
                (id, title, category, summary, content_json, is_active)
                VALUES (%s, %s, %s, %s, %s::jsonb, %s)""",
                (
                    module["id"],
                    module["title"],
                    module["category"],
                    module["summary"],
                    json.dumps(module["content"]),
                    module["is_active"],
                ),
            )
            summary["modules_inserted"] += 1
        else:
            cursor.execute(
                """UPDATE awareness_modules SET title=%s, category=%s, summary=%s,
                content_json=%s::jsonb, is_active=%s WHERE id=%s""",
                (
                    module["title"],
                    module["category"],
                    module["summary"],
                    json.dumps(module["content"]),
                    module["is_active"],
                    module["id"],
                ),
            )
            summary["modules_updated"] += 1

    quiz_ids = {}
    for quiz in payload["quizzes"]:
        category_id = category_ids.get(quiz["category_slug"] or "")
        cursor.execute("SELECT id FROM quizzes WHERE slug=%s", (quiz["slug"],))
        row = cursor.fetchone()
        if row is None:
            cursor.execute(
                """INSERT INTO quizzes (slug, title, description, category_id,
                difficulty, status, questions_per_quiz, random_selection, shuffle_questions,
                shuffle_answers, is_public, time_limit_minutes, passing_score, max_attempts,
                available_from, available_until, mode, allow_retakes, show_correct_answers,
                show_explanations, enable_review)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                RETURNING id""",
                (
                    quiz["slug"],
                    quiz["title"],
                    quiz["description"],
                    category_id,
                    quiz["difficulty"],
                    quiz["status"],
                    quiz["questions_per_quiz"],
                    quiz["random_selection"],
                    quiz["shuffle_questions"],
                    quiz["shuffle_answers"],
                    quiz.get("is_public", False),
                    quiz.get("time_limit_minutes"),
                    quiz.get("passing_score"),
                    quiz.get("max_attempts"),
                    quiz.get("available_from"),
                    quiz.get("available_until"),
                    quiz.get("mode", "practice"),
                    quiz.get("allow_retakes", True),
                    quiz.get("show_correct_answers", True),
                    quiz.get("show_explanations", True),
                    quiz.get("enable_review", True),
                ),
            )
            quiz_ids[quiz["slug"]] = cursor.fetchone()["id"]
            summary["quizzes_inserted"] += 1
        else:
            cursor.execute(
                """UPDATE quizzes SET title=%s, description=%s, category_id=%s,
                difficulty=%s, status=%s, questions_per_quiz=%s, random_selection=%s,
                shuffle_questions=%s, shuffle_answers=%s, is_public=%s, time_limit_minutes=%s,
                passing_score=%s, max_attempts=%s, available_from=%s, available_until=%s,
                mode=%s, allow_retakes=%s, show_correct_answers=%s, show_explanations=%s,
                enable_review=%s, updated_at=CURRENT_TIMESTAMP
                WHERE id=%s""",
                (
                    quiz["title"],
                    quiz["description"],
                    category_id,
                    quiz["difficulty"],
                    quiz["status"],
                    quiz["questions_per_quiz"],
                    quiz["random_selection"],
                    quiz["shuffle_questions"],
                    quiz["shuffle_answers"],
                    quiz.get("is_public", False),
                    quiz.get("time_limit_minutes"),
                    quiz.get("passing_score"),
                    quiz.get("max_attempts"),
                    quiz.get("available_from"),
                    quiz.get("available_until"),
                    quiz.get("mode", "practice"),
                    quiz.get("allow_retakes", True),
                    quiz.get("show_correct_answers", True),
                    quiz.get("show_explanations", True),
                    quiz.get("enable_review", True),
                    row["id"],
                ),
            )
            quiz_ids[quiz["slug"]] = row["id"]
            summary["quizzes_updated"] += 1

    wanted = {}
    for link in payload["quizQuestions"]:
        quiz_id = quiz_ids.get(link["quiz_slug"])
        if quiz_id is None:
            continue
        wanted.setdefault(quiz_id, set()).add(link["question_id"])
        cursor.execute(
            """INSERT INTO quiz_questions (quiz_id, question_id, position)
            VALUES (%s, %s, %s)
            ON CONFLICT (quiz_id, question_id) DO UPDATE SET position = EXCLUDED.position""",
            (quiz_id, link["question_id"], link["position"]),
        )
        summary["links_added"] += 1

    for quiz_id, question_ids in wanted.items():
        cursor.execute(
            """SELECT question_id FROM quiz_questions WHERE quiz_id=%s""", (quiz_id,)
        )
        current = {row["question_id"] for row in cursor.fetchall()}
        stale = current - question_ids
        if stale:
            cursor.execute(
                """DELETE FROM quiz_questions WHERE quiz_id=%s AND question_id = ANY(%s)""",
                (quiz_id, list(stale)),
            )
            summary["links_removed"] += len(stale)

    for key, value in payload["settings"].items():
        cursor.execute(
            """INSERT INTO app_settings (key, value, updated_at)
            VALUES (%s, %s::jsonb, CURRENT_TIMESTAMP)
            ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value,
            updated_at = CURRENT_TIMESTAMP""",
            (key, json.dumps(value)),
        )
        summary["settings_updated"] += 1

    return summary


def create_backup(cursor, reason="manual", label="", retention=DEFAULT_RETENTION):
    """Store a backup of the current content and return (id, created_at, counts)."""
    if reason not in REASONS:
        reason = "manual"
    payload = build_payload(cursor)
    cursor.execute(
        """INSERT INTO content_backups (label, reason, payload)
        VALUES (%s, %s, %s::jsonb) RETURNING id, created_at""",
        (label[:120], reason, json.dumps(payload)),
    )
    row = cursor.fetchone()
    prune_backups(cursor, retention)
    counts = {
        "categories": len(payload["categories"]),
        "questions": len(payload["questions"]),
        "modules": len(payload["modules"]),
        "quizzes": len(payload["quizzes"]),
    }
    return row["id"], row["created_at"], counts


def prune_backups(cursor, retention=DEFAULT_RETENTION):
    """Keep the newest `retention` backups; older ones are removed."""
    retention = max(1, int(retention or DEFAULT_RETENTION))
    cursor.execute(
        """DELETE FROM content_backups WHERE id IN (
        SELECT id FROM content_backups ORDER BY created_at DESC, id DESC OFFSET %s
    )""",
        (retention,),
    )
    return cursor.rowcount


def list_backups(cursor, limit=50):
    cursor.execute(
        """SELECT id, label, reason, created_at,
        jsonb_array_length(payload->'questions') AS question_count,
        jsonb_array_length(payload->'quizzes') AS quiz_count,
        jsonb_array_length(payload->'modules') AS module_count,
        pg_column_size(payload) AS size_bytes
        FROM content_backups ORDER BY created_at DESC, id DESC LIMIT %s""",
        (limit,),
    )
    return cursor.fetchall()


def load_backup(cursor, backup_id):
    cursor.execute(
        "SELECT id, label, reason, payload, created_at FROM content_backups WHERE id=%s",
        (backup_id,),
    )
    return cursor.fetchone()


def diff_payload(cursor, payload):
    """Describe what applying this backup would change, without writing anything."""
    diff = {
        "categories_new": 0,
        "categories_updated": 0,
        "questions_new": 0,
        "questions_updated": 0,
        "modules_new": 0,
        "modules_updated": 0,
        "quizzes_new": 0,
        "quizzes_updated": 0,
    }
    cursor.execute("SELECT slug FROM categories")
    slugs = {row["slug"] for row in cursor.fetchall()}
    for category in payload["categories"]:
        if category["slug"] in slugs:
            diff["categories_updated"] += 1
        else:
            diff["categories_new"] += 1

    cursor.execute("SELECT id FROM questions")
    ids = {row["id"] for row in cursor.fetchall()}
    for question in payload["questions"]:
        if question["id"] in ids:
            diff["questions_updated"] += 1
        else:
            diff["questions_new"] += 1

    cursor.execute("SELECT id FROM awareness_modules")
    module_ids = {row["id"] for row in cursor.fetchall()}
    for module in payload["modules"]:
        if module["id"] in module_ids:
            diff["modules_updated"] += 1
        else:
            diff["modules_new"] += 1

    cursor.execute("SELECT slug FROM quizzes")
    quiz_slugs = {row["slug"] for row in cursor.fetchall()}
    for quiz in payload["quizzes"]:
        if quiz["slug"] in quiz_slugs:
            diff["quizzes_updated"] += 1
        else:
            diff["quizzes_new"] += 1
    return diff
