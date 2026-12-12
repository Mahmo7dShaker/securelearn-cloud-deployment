"""Public SecureLearn awareness and quiz routes."""
import hmac

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

from app.db import get_db_connection
from app.scoring import calculate_score

main_bp = Blueprint("main", __name__)


def _valid_csrf_token():
    supplied = request.form.get("_csrf_token", "")
    expected = session.get("_csrf_token", "")
    return bool(supplied and expected and hmac.compare_digest(supplied, expected))


@main_bp.get("/")
def index():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("""
                SELECT c.id, c.name, c.slug, COUNT(q.id)::int AS question_count
                FROM categories c
                LEFT JOIN questions q ON q.category_id = c.id AND q.is_active = TRUE
                GROUP BY c.id
                ORDER BY c.name
            """)
            categories = cur.fetchall()
        return render_template("index.html", categories=categories)
    except Exception:
        current_app.logger.exception("Home page could not load categories.")
        return render_template("error.html"), 503


@main_bp.get("/quiz")
def quiz():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("""
                SELECT q.id, q.question_text, q.options, q.question_type,
                       q.scenario_context, c.name AS category_name
                FROM questions q
                JOIN categories c ON c.id = q.category_id
                WHERE q.is_active = TRUE
                ORDER BY c.name, q.id
            """)
            questions = cur.fetchall()
        if not questions:
            return render_template("error.html", message="No active quiz questions are configured."), 503
        return render_template("quiz.html", questions=questions)
    except Exception:
        current_app.logger.exception("Quiz questions could not be loaded.")
        return render_template("error.html"), 503


@main_bp.post("/submit")
def submit():
    if not _valid_csrf_token():
        return "Invalid or expired form token. Refresh the quiz and try again.", 400

    participant_name = request.form.get("participant_name", "").strip()[:100]
    if not participant_name:
        flash("Enter your name before submitting the quiz.", "error")
        return redirect(url_for("main.quiz"))

    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("""
                SELECT id, options, correct_option
                FROM questions
                WHERE is_active = TRUE
                ORDER BY id
            """)
            questions = cur.fetchall()
            if not questions:
                flash("No active questions are available.", "error")
                return redirect(url_for("main.quiz"))

            answers = []
            correct_count = 0
            for question in questions:
                raw_answer = request.form.get(f"question_{question['id']}")
                try:
                    selected_option = int(raw_answer)
                except (TypeError, ValueError):
                    flash("Answer every question before submitting.", "error")
                    return redirect(url_for("main.quiz"))

                if selected_option < 0 or selected_option >= len(question["options"]):
                    flash("One or more submitted answers are invalid.", "error")
                    return redirect(url_for("main.quiz"))

                is_correct = selected_option == question["correct_option"]
                correct_count += int(is_correct)
                answers.append((question["id"], selected_option, is_correct))

            total_questions = len(questions)
            score_percent = calculate_score(correct_count, total_questions)
            cur.execute("""
                INSERT INTO quiz_results
                    (participant_name, score, total_questions, correct_answers, score_percent)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
            """, (participant_name, correct_count, total_questions, correct_count, score_percent))
            result_id = cur.fetchone()["id"]

            cur.executemany("""
                INSERT INTO result_answers
                    (result_id, question_id, selected_option, is_correct)
                VALUES (%s, %s, %s, %s)
            """, [(result_id, qid, selected, correct) for qid, selected, correct in answers])

        return redirect(url_for("main.result", result_id=result_id))
    except Exception:
        current_app.logger.exception("Quiz submission could not be saved.")
        return render_template("error.html"), 503


@main_bp.get("/results/<int:result_id>")
def result(result_id):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("""
                SELECT id, participant_name, score, total_questions,
                       correct_answers, score_percent, submitted_at
                FROM quiz_results WHERE id = %s
            """, (result_id,))
            result_row = cur.fetchone()
            if result_row is None:
                return "Result not found", 404
            cur.execute("""
                SELECT q.question_text, q.options, q.correct_option,
                       q.explanation, q.question_type, q.scenario_context,
                       c.name AS category_name, ra.selected_option, ra.is_correct
                FROM result_answers ra
                JOIN questions q ON q.id = ra.question_id
                JOIN categories c ON c.id = q.category_id
                WHERE ra.result_id = %s
                ORDER BY q.id
            """, (result_id,))
            answers = cur.fetchall()
        incorrect_count = result_row["total_questions"] - result_row["correct_answers"]
        return render_template(
            "result.html", result=result_row, answers=answers,
            incorrect_count=incorrect_count,
        )
    except Exception:
        current_app.logger.exception("Stored quiz result could not be loaded.")
        return render_template("error.html"), 503


@main_bp.get("/history")
def history():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("""
                SELECT id, participant_name, score_percent, correct_answers,
                       total_questions, submitted_at
                FROM quiz_results
                ORDER BY submitted_at DESC, id DESC
                LIMIT 100
            """)
            attempts = cur.fetchall()
        return render_template("history.html", attempts=attempts)
    except Exception:
        current_app.logger.exception("Attempt history could not be loaded.")
        return render_template("error.html"), 503


@main_bp.get("/health")
def health():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        return {"application": "ok", "database": "connected"}, 200
    except Exception:
        current_app.logger.exception("Health check database query failed.")
        return {"application": "ok", "database": "unavailable"}, 503
