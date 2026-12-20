"""Idempotently import the reference's awareness content into PostgreSQL."""

import json
import os
import re
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

ROOT = Path(__file__).resolve().parent.parent
MODULES = json.loads(
    (ROOT / "content/awareness_modules.json").read_text(encoding="utf-8")
)
QUESTIONS = json.loads(
    (ROOT / "content/quiz_questions.json").read_text(encoding="utf-8")
)
URL = os.environ.get("DATABASE_URL")


def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:80]


def validate_content():
    if len(MODULES) != 15 or len(QUESTIONS) != 32:
        raise ValueError("Expected exactly 15 modules and 32 reference questions.")
    module_ids = [m.get("id") for m in MODULES]
    if len(set(module_ids)) != len(module_ids):
        raise ValueError("Duplicate module IDs.")
    question_keys = set()
    for q in QUESTIONS:
        key = (q.get("category"), q.get("question"))
        if not all(isinstance(v, str) and v.strip() for v in key):
            raise ValueError("Question category and text are required.")
        if key in question_keys:
            raise ValueError(f"Duplicate question: {q['question']}")
        question_keys.add(key)
        options = q.get("options")
        correct = q.get("correct_index")
        if (
            not isinstance(options, list)
            or not 2 <= len(options) <= 8
            or any(not isinstance(x, str) or not x.strip() for x in options)
            or type(correct) is not int
            or not 0 <= correct < len(options)
        ):
            raise ValueError(f"Invalid options/correct answer: {q['question']}")
        if not isinstance(q.get("explanation"), str) or not q["explanation"].strip():
            raise ValueError(f"Missing explanation: {q['question']}")
        if q.get("question_type") not in ("mcq", "scenario"):
            raise ValueError(f"Invalid question type: {q['question']}")


validate_content()
if not URL or "CHANGE_ME" in URL:
    raise SystemExit("DATABASE_URL is not configured.")

with psycopg.connect(URL) as conn:
    with conn.cursor() as cur:
        # Create every course category before inserting lessons. On databases upgraded
        # through migration_lms_foundation.sql, awareness_modules.course_id is NOT NULL.
        category_names = {q["category"] for q in QUESTIONS}
        category_names.update(module["category"] for module in MODULES)
        category_ids = {}
        for category in sorted(category_names):
            cur.execute(
                """INSERT INTO categories(name,slug,description) VALUES(%s,%s,%s)
                ON CONFLICT(slug) DO UPDATE SET name=EXCLUDED.name,
                description=EXCLUDED.description RETURNING id""",
                (category, slug(category), f"Cybersecurity awareness: {category}."),
            )
            category_ids[category] = cur.fetchone()[0]

        cur.execute("""SELECT column_name FROM information_schema.columns
            WHERE table_schema=current_schema() AND table_name='awareness_modules'
            AND column_name IN ('course_id','sort_order')""")
        module_columns = {row[0] for row in cur.fetchall()}
        for position, module in enumerate(MODULES):
            values = (
                module["id"],
                module["title"],
                module["category"],
                module["summary"],
                Jsonb(module),
            )
            if "course_id" in module_columns and "sort_order" in module_columns:
                cur.execute(
                    """INSERT INTO awareness_modules
                    (id,title,category,summary,content_json,course_id,sort_order)
                    VALUES(%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT(id) DO UPDATE SET title=EXCLUDED.title,
                    category=EXCLUDED.category,summary=EXCLUDED.summary,
                    content_json=EXCLUDED.content_json,course_id=EXCLUDED.course_id,
                    sort_order=EXCLUDED.sort_order""",
                    (*values, category_ids[module["category"]], position),
                )
            elif "course_id" in module_columns:
                cur.execute(
                    """INSERT INTO awareness_modules
                    (id,title,category,summary,content_json,course_id)
                    VALUES(%s,%s,%s,%s,%s,%s)
                    ON CONFLICT(id) DO UPDATE SET title=EXCLUDED.title,
                    category=EXCLUDED.category,summary=EXCLUDED.summary,
                    content_json=EXCLUDED.content_json,course_id=EXCLUDED.course_id""",
                    (*values, category_ids[module["category"]]),
                )
            else:
                cur.execute(
                    """INSERT INTO awareness_modules(id,title,category,summary,content_json)
                    VALUES(%s,%s,%s,%s,%s)
                    ON CONFLICT(id) DO UPDATE SET title=EXCLUDED.title,
                    category=EXCLUDED.category,summary=EXCLUDED.summary,
                    content_json=EXCLUDED.content_json""",
                    values,
                )

        # Keep the demo questions in categories this content does not cover, and retire the
        # older wording inside the categories it does cover. Nothing is deleted.
        cur.execute(
            "UPDATE questions SET is_active=FALSE WHERE category_id = ANY(%s)",
            (list(category_ids.values()),),
        )
        cur.execute("""SELECT EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_schema=current_schema() AND table_name='questions'
              AND column_name='correct_options')""")
        has_correct_options = cur.fetchone()[0]

        for question in QUESTIONS:
            category_id = category_ids[question["category"]]
            cur.execute(
                """SELECT id FROM questions
                WHERE question_text=%s AND category_id=%s ORDER BY id LIMIT 1""",
                (question["question"], category_id),
            )
            existing = cur.fetchone()
            values = (
                question["question"],
                Jsonb(question["options"]),
                question["correct_index"],
                question["explanation"],
                category_id,
                question["question_type"],
                question.get("scenario_context"),
            )
            if existing and has_correct_options:
                cur.execute(
                    """UPDATE questions SET question_text=%s,options=%s,correct_option=%s,
                    explanation=%s,category_id=%s,question_type=%s,scenario_context=%s,
                    correct_options=ARRAY[%s],is_active=TRUE WHERE id=%s""",
                    (*values, question["correct_index"], existing[0]),
                )
            elif existing:
                cur.execute(
                    """UPDATE questions SET question_text=%s,options=%s,correct_option=%s,
                    explanation=%s,category_id=%s,question_type=%s,scenario_context=%s,is_active=TRUE
                    WHERE id=%s""",
                    (*values, existing[0]),
                )
            elif has_correct_options:
                cur.execute(
                    """INSERT INTO questions(question_text,options,correct_option,explanation,
                    category_id,question_type,scenario_context,is_active,correct_options)
                    VALUES(%s,%s,%s,%s,%s,%s,%s,TRUE,ARRAY[%s])""",
                    (*values, question["correct_index"]),
                )
            else:
                cur.execute(
                    """INSERT INTO questions(question_text,options,correct_option,explanation,
                    category_id,question_type,scenario_context,is_active)
                    VALUES(%s,%s,%s,%s,%s,%s,%s,TRUE)""",
                    values,
                )

        # Deactivating the demo questions above would leave every seeded quiz with nothing to
        # ask. Give each category with active questions a published quiz, and link the active
        # questions into the quiz that owns their category. Additive and idempotent: existing
        # quiz_questions rows (and therefore historical attempts) are left alone.
        cur.execute("""INSERT INTO quizzes (slug,title,description,category_id,status,
                questions_per_quiz,is_public)
            SELECT c.slug,c.name,c.description,c.id,'published',10,TRUE
            FROM categories c
            WHERE EXISTS (SELECT 1 FROM questions q
                          WHERE q.category_id=c.id AND q.is_active=TRUE)
            ON CONFLICT (slug) DO NOTHING""")
        cur.execute("""INSERT INTO quiz_questions (quiz_id,question_id,position)
            SELECT z.id,q.id,(ROW_NUMBER() OVER (PARTITION BY z.id ORDER BY q.id)-1)
            FROM quizzes z
            JOIN questions q ON q.category_id=z.category_id AND q.is_active=TRUE
            ON CONFLICT (quiz_id,question_id) DO NOTHING""")
        cur.execute("""SELECT COUNT(*) FROM quizzes z WHERE z.status='published'
            AND NOT EXISTS (SELECT 1 FROM quiz_questions qq JOIN questions q ON q.id=qq.question_id
                            WHERE qq.quiz_id=z.id AND q.is_active=TRUE)""")
        empty_quizzes = cur.fetchone()[0]
        if empty_quizzes:
            raise RuntimeError(
                f"Import left {empty_quizzes} published quizzes without questions."
            )

        cur.execute("SELECT COUNT(*) FROM awareness_modules")
        module_count = cur.fetchone()[0]
        imported_ids = list(category_ids.values())
        cur.execute(
            """SELECT COUNT(*) FROM questions
            WHERE is_active=TRUE AND category_id = ANY(%s)""",
            (imported_ids,),
        )
        question_count = cur.fetchone()[0]
        cur.execute(
            """SELECT COUNT(DISTINCT category_id) FROM questions
            WHERE is_active=TRUE AND category_id = ANY(%s)""",
            (imported_ids,),
        )
        category_count = cur.fetchone()[0]
        cur.execute(
            """SELECT COUNT(*) FROM questions WHERE is_active=TRUE
            AND question_type='scenario' AND category_id = ANY(%s)""",
            (imported_ids,),
        )
        scenario_count = cur.fetchone()[0]
        if (module_count, question_count, category_count, scenario_count) != (
            15,
            32,
            10,
            14,
        ):
            raise RuntimeError(
                "Import verification failed: "
                f"{(module_count, question_count, category_count, scenario_count)}"
            )
    conn.commit()

print(
    f"Verified {module_count} modules, {question_count} active questions, "
    f"{category_count} categories, {scenario_count} scenario questions."
)
