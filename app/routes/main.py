"""SecureLearn awareness, category quiz and saved-results routes."""
import hmac
import json
import re

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.db import get_db_connection
from app.scoring import calculate_score

main_bp = Blueprint("main", __name__)
SNAPSHOT_SALT = "securelearn-quiz-snapshot-v1"
SNAPSHOT_MAX_AGE_SECONDS = 60 * 60 * 4
MAX_QUIZ_QUESTIONS = 10


def _valid_csrf_token():
    supplied = request.form.get("_csrf_token", "")
    expected = session.get("_csrf_token", "")
    return bool(supplied and expected and hmac.compare_digest(supplied, expected))


def _snapshot_serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=SNAPSHOT_SALT)


def _valid_snapshot(questions):
    """Validate every field used by grading, rendering and persistence."""
    if not isinstance(questions, list) or not 1 <= len(questions) <= MAX_QUIZ_QUESTIONS:
        return False
    seen = set()
    for q in questions:
        if not isinstance(q, dict):
            return False
        qid, options, correct = q.get("id"), q.get("options"), q.get("correct_option")
        if type(qid) is not int or qid <= 0 or qid in seen:
            return False
        seen.add(qid)
        if (not isinstance(options, list) or not 2 <= len(options) <= 8
                or any(not isinstance(option, str) or not option.strip() or len(option) > 500 for option in options)):
            return False
        if type(correct) is not int or not 0 <= correct < len(options):
            return False
        for field, limit in (("question_text", 2000), ("explanation", 3000), ("category_name", 80)):
            value = q.get(field)
            if not isinstance(value, str) or not value.strip() or len(value) > limit:
                return False
        if q.get("question_type") not in ("mcq", "scenario"):
            return False
        context = q.get("scenario_context")
        if context is not None and (not isinstance(context, str) or len(context) > 2000):
            return False
        if type(q.get("category_id")) is not int or q["category_id"] <= 0:
            return False
    return True


@main_bp.get("/")
def index():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("""SELECT c.id,c.name,c.slug,COUNT(q.id)::int AS question_count
                FROM categories c JOIN questions q ON q.category_id=c.id AND q.is_active=TRUE
                GROUP BY c.id ORDER BY c.name""")
            categories = cur.fetchall()
            cur.execute("SELECT COUNT(*)::int AS n FROM awareness_modules")
            module_count = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*)::int AS n FROM questions WHERE is_active=TRUE")
            question_count = cur.fetchone()["n"]
        return render_template("index.html", categories=categories,
                               module_count=module_count, question_count=question_count)
    except Exception:
        current_app.logger.exception("Home page could not load.")
        return render_template("error.html"), 503


@main_bp.get("/academy")
def academy():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT id,title,category,summary,content_json FROM awareness_modules ORDER BY id")
            modules = cur.fetchall()
        return render_template("academy.html", modules=modules)
    except Exception:
        current_app.logger.exception("Security Academy could not load.")
        return render_template("error.html"), 503


@main_bp.get("/academy/<int:module_id>")
def module_detail(module_id):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT content_json FROM awareness_modules WHERE id=%s", (module_id,))
            row = cur.fetchone()
        if row is None:
            return "Learning module not found", 404
        content = row["content_json"]
        if isinstance(content, str):
            content = json.loads(content)
        return render_template("module.html", module=content)
    except Exception:
        current_app.logger.exception("Learning module could not load.")
        return render_template("error.html"), 503


@main_bp.get("/quiz")
def quiz():
    """Show category selection first, then a short quiz for that category."""
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("""SELECT c.id,c.name,c.slug,COUNT(q.id)::int AS question_count
                FROM categories c JOIN questions q ON q.category_id=c.id AND q.is_active=TRUE
                GROUP BY c.id ORDER BY c.name""")
            categories = cur.fetchall()
            slug = request.args.get("category", "").strip().lower()
            if not slug:
                return render_template("quiz.html", categories=categories, questions=None)
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
                return "Invalid quiz category.", 400
            cur.execute("SELECT id,name,slug FROM categories WHERE slug=%s", (slug,))
            selected_category = cur.fetchone()
            if selected_category is None:
                return "Quiz category not found.", 404
            cur.execute("""SELECT q.id,q.question_text,q.options,q.question_type,q.scenario_context,
                q.explanation,q.correct_option,c.id AS category_id,c.name AS category_name
                FROM questions q JOIN categories c ON c.id=q.category_id
                WHERE q.is_active=TRUE AND c.id=%s ORDER BY q.id LIMIT %s""",
                (selected_category["id"], MAX_QUIZ_QUESTIONS))
            questions = cur.fetchall()
        if not questions:
            return "No active questions in this category.", 404
        snapshot = [{
            "id": q["id"], "question_text": q["question_text"], "options": q["options"],
            "correct_option": q["correct_option"], "explanation": q["explanation"],
            "question_type": q["question_type"], "scenario_context": q["scenario_context"],
            "category_id": q["category_id"], "category_name": q["category_name"],
        } for q in questions]
        if not _valid_snapshot(snapshot):
            current_app.logger.error("Question bank contains an invalid question snapshot.")
            return render_template("error.html"), 503
        token = _snapshot_serializer().dumps(snapshot)
        return render_template("quiz.html", categories=categories, questions=questions,
                               snapshot_token=token, selected_category=selected_category)
    except Exception:
        current_app.logger.exception("Quiz could not load.")
        return render_template("error.html"), 503


@main_bp.post("/submit")
def submit():
    if not _valid_csrf_token():
        return "Invalid or expired form token. Refresh the quiz and try again.", 400
    try:
        questions = _snapshot_serializer().loads(
            request.form.get("quiz_snapshot", ""), max_age=SNAPSHOT_MAX_AGE_SECONDS
        )
    except (BadSignature, SignatureExpired, TypeError):
        return "Invalid or expired quiz snapshot. Refresh the quiz and try again.", 400
    if not _valid_snapshot(questions):
        return "Invalid quiz snapshot. Refresh the quiz and try again.", 400

    expected_fields = {"_csrf_token", "quiz_snapshot"}
    expected_fields.update(f"question_{q['id']}" for q in questions)
    if set(request.form.keys()) != expected_fields:
        return "Unexpected or missing form fields. Refresh the quiz and try again.", 400
    if any(len(request.form.getlist(field)) != 1 for field in expected_fields):
        return "Duplicate form fields are not accepted. Refresh the quiz and try again.", 400

    answers = []
    for q in questions:
        raw = request.form.get(f"question_{q['id']}", "")
        if raw == "":
            flash("Answer every question before submitting.", "error")
            return redirect(url_for("main.quiz"))
        if not re.fullmatch(r"\d{1,2}", raw):
            return "One or more submitted answers are invalid.", 400
        selected = int(raw)
        if selected >= len(q["options"]):
            return "One or more submitted answers are invalid.", 400
        answers.append((q, selected, selected == q["correct_option"]))

    correct = sum(int(ok) for _, _, ok in answers)
    score = calculate_score(correct, len(answers))
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            # No participant identity is collected: attempts are anonymous and shared.
            cur.execute("""INSERT INTO quiz_results
                (participant_name,score,total_questions,correct_answers,score_percent)
                VALUES('Anonymous',%s,%s,%s,%s) RETURNING id""",
                (correct, len(answers), correct, score))
            result_id = cur.fetchone()["id"]
            cur.executemany("""INSERT INTO result_answers
                (result_id,question_id,selected_option,is_correct,snapshot_question_text,
                 snapshot_options,snapshot_correct_option,snapshot_explanation,snapshot_question_type,
                 snapshot_scenario_context,snapshot_category_name)
                VALUES(%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s)""", [
                (result_id,q["id"],selected,ok,q["question_text"],json.dumps(q["options"]),
                 q["correct_option"],q["explanation"],q["question_type"],
                 q["scenario_context"],q["category_name"])
                for q,selected,ok in answers
            ])
        return redirect(url_for("main.result", result_id=result_id))
    except Exception:
        current_app.logger.exception("Quiz submission could not be saved.")
        return render_template("error.html"), 503


@main_bp.get("/results/<int:result_id>")
def result(result_id):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("""SELECT id,score,total_questions,correct_answers,score_percent,submitted_at
                FROM quiz_results WHERE id=%s""", (result_id,))
            result_row = cur.fetchone()
            if result_row is None:
                return "Result not found", 404
            cur.execute("""SELECT COALESCE(ra.snapshot_question_text,q.question_text) AS question_text,
                COALESCE(ra.snapshot_options,q.options) AS options,
                COALESCE(ra.snapshot_correct_option,q.correct_option) AS correct_option,
                COALESCE(ra.snapshot_explanation,q.explanation) AS explanation,
                COALESCE(ra.snapshot_question_type,q.question_type) AS question_type,
                CASE WHEN ra.snapshot_question_text IS NOT NULL THEN ra.snapshot_scenario_context
                     ELSE q.scenario_context END AS scenario_context,
                COALESCE(ra.snapshot_category_name,c.name) AS category_name,
                ra.selected_option,ra.is_correct
                FROM result_answers ra LEFT JOIN questions q ON q.id=ra.question_id
                LEFT JOIN categories c ON c.id=q.category_id
                WHERE ra.result_id=%s ORDER BY ra.id""", (result_id,))
            answers = cur.fetchall()
        return render_template("result.html", result=result_row, answers=answers,
                               incorrect_count=result_row["total_questions"]-result_row["correct_answers"])
    except Exception:
        current_app.logger.exception("Stored result could not load.")
        return render_template("error.html"), 503


@main_bp.get("/dashboard")
def dashboard():
    # Retain the old URL for bookmarks, but keep the project within the simple-results scope.
    return redirect(url_for("main.history"))


@main_bp.get("/history")
def history():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("""SELECT id,score_percent,correct_answers,total_questions,submitted_at
                FROM quiz_results ORDER BY submitted_at DESC,id DESC LIMIT 100""")
            attempts = cur.fetchall()
        return render_template("history.html", attempts=attempts)
    except Exception:
        current_app.logger.exception("History could not load.")
        return render_template("error.html"), 503


@main_bp.get("/health")
def health():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        return {"application": "ok", "database": "connected"}, 200
    except Exception:
        current_app.logger.exception("Health check failed.")
        return {"application": "ok", "database": "unavailable"}, 503
