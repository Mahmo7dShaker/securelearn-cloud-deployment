"""Admin routes for quizzes: CRUD, status changes, duplicate and question membership."""

import json
import re

from flask import (
    Blueprint,
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from app import activity, backup, quizzes
from app.db import get_db_connection
from app.routes.admin import _csrf_rejected, _valid_csrf_token, admin_required

admin_quizzes_bp = Blueprint("admin_quizzes", __name__, url_prefix="/admin/quizzes")


def _category_options(cursor):
    cursor.execute("SELECT id,name FROM categories WHERE is_active=TRUE ORDER BY name")
    return cursor.fetchall()


def _quiz_row(cursor, quiz_id):
    cursor.execute(
        """SELECT z.id, z.slug, z.title, z.description, z.category_id,
        z.difficulty, z.status, z.questions_per_quiz, z.sort_order, z.random_selection,
        z.shuffle_questions, z.shuffle_answers, z.is_public, z.time_limit_minutes, z.passing_score,
        z.max_attempts, z.available_from, z.available_until, z.mode, z.allow_retakes,
        z.show_correct_answers, z.show_explanations, z.enable_review, z.created_at, z.updated_at,
        c.name AS category_name
        FROM quizzes z LEFT JOIN categories c ON c.id = z.category_id
        WHERE z.id = %s""",
        (quiz_id,),
    )
    return cursor.fetchone()


def _unique_slug(cursor, base):
    slug = base
    suffix = 2
    while True:
        cursor.execute("SELECT 1 FROM quizzes WHERE slug = %s", (slug,))
        if cursor.fetchone() is None:
            return slug
        slug = f"{base[:74]}-{suffix}"
        suffix += 1


def _quiz_list_rows(cursor, status_filter, term, sort):
    clauses = []
    params = []
    if status_filter in ("draft", "published", "archived"):
        clauses.append("z.status = %s")
        params.append(status_filter)
    if term:
        clauses.append("(z.title ILIKE %s OR z.slug ILIKE %s)")
        params.extend([f"%{term}%", f"%{term}%"])
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    order = {
        "title": "z.title",
        "questions": "question_count DESC, z.title",
        "status": "z.status, z.title",
        "updated": "z.updated_at DESC",
    }.get(sort, "z.updated_at DESC")
    cursor.execute(
        f"""SELECT z.id, z.slug, z.title, z.status, z.difficulty,
        z.questions_per_quiz, z.updated_at, c.name AS category_name,
        (SELECT COUNT(*)::int FROM quiz_questions qq WHERE qq.quiz_id = z.id) AS question_count
        FROM quizzes z LEFT JOIN categories c ON c.id = z.category_id
        {where} ORDER BY {order}""",
        params,
    )
    return cursor.fetchall()


def _render_list(cursor, status_filter, term, sort, errors=None, status=200):
    rows = _quiz_list_rows(cursor, status_filter, term, sort)
    return render_template(
        "admin_quizzes.html",
        quizzes=rows,
        status_filter=status_filter,
        term=term,
        sort=sort,
        errors=errors or [],
        active_page="quizzes",
    ), status


@admin_quizzes_bp.get("")
@admin_quizzes_bp.get("/")
@admin_required
def quiz_list():
    status_filter = (request.args.get("status") or "all").strip().lower()
    term = (request.args.get("q") or "").strip()[:100]
    sort = (request.args.get("sort") or "updated").strip().lower()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            return _render_list(cur, status_filter, term, sort)
    except Exception:
        current_app.logger.exception("Quiz list could not load.")
        return render_template("error.html"), 503


def _form_values(form=None, quiz=None):
    if quiz is not None:
        return {
            "title": quiz["title"],
            "slug": quiz["slug"],
            "description": quiz["description"],
            "category_id": quiz["category_id"],
            "difficulty": quiz["difficulty"],
            "status": quiz["status"],
            "sort_order": quiz.get("sort_order", 0),
            "questions_per_quiz": quiz["questions_per_quiz"],
            "random_selection": quiz["random_selection"],
            "shuffle_questions": quiz["shuffle_questions"],
            "shuffle_answers": quiz["shuffle_answers"],
            "time_limit_minutes": quiz.get("time_limit_minutes") or "",
            "passing_score": quiz.get("passing_score")
            if quiz.get("passing_score") is not None
            else 70,
            "max_attempts": quiz.get("max_attempts") or "",
            "available_from": quiz["available_from"].strftime("%Y-%m-%d %H:%M")
            if quiz.get("available_from")
            else "",
            "available_until": quiz["available_until"].strftime("%Y-%m-%d %H:%M")
            if quiz.get("available_until")
            else "",
            "mode": quiz.get("mode", "practice"),
            "is_public": False,
            "allow_retakes": quiz.get("allow_retakes", True),
            "show_correct_answers": quiz.get("show_correct_answers", True),
            "show_explanations": quiz.get("show_explanations", True),
            "enable_review": quiz.get("enable_review", True),
        }
    if form is not None:
        return {
            "title": form.get("title", ""),
            "slug": form.get("slug", ""),
            "description": form.get("description", ""),
            "category_id": form.get("category_id", ""),
            "difficulty": form.get("difficulty", "beginner"),
            "status": form.get("status", "draft"),
            "sort_order": form.get("sort_order", 0),
            "questions_per_quiz": form.get("questions_per_quiz", 10),
            "random_selection": form.get("random_selection") == "1",
            "shuffle_questions": form.get("shuffle_questions") == "1",
            "shuffle_answers": form.get("shuffle_answers") == "1",
            "time_limit_minutes": form.get("time_limit_minutes", ""),
            "passing_score": form.get("passing_score", 70),
            "max_attempts": form.get("max_attempts", ""),
            "available_from": form.get("available_from", ""),
            "available_until": form.get("available_until", ""),
            "mode": form.get("mode", "practice"),
            "is_public": False,
            "allow_retakes": form.get("allow_retakes") == "1",
            "show_correct_answers": form.get("show_correct_answers") == "1",
            "show_explanations": form.get("show_explanations") == "1",
            "enable_review": form.get("enable_review") == "1",
        }
    return {
        "title": "",
        "slug": "",
        "description": "",
        "category_id": "",
        "difficulty": "beginner",
        "status": "draft",
        "sort_order": 0,
        "questions_per_quiz": 10,
        "random_selection": False,
        "shuffle_questions": False,
        "shuffle_answers": False,
        "time_limit_minutes": "",
        "passing_score": 70,
        "max_attempts": "",
        "available_from": "",
        "available_until": "",
        "mode": "practice",
        "is_public": False,
        "allow_retakes": True,
        "show_correct_answers": True,
        "show_explanations": True,
        "enable_review": True,
    }


def _render_form(cursor, values, errors, quiz_id=None, status=200):
    categories = _category_options(cursor)
    return render_template(
        "admin_quiz_form.html",
        values=values,
        errors=errors,
        quiz_id=quiz_id,
        categories=categories,
        active_page="quizzes",
        minimum=quizzes.MIN_QUESTIONS_PER_QUIZ,
        maximum=quizzes.MAX_QUESTIONS_PER_QUIZ,
    ), status


@admin_quizzes_bp.route("/new", methods=["GET", "POST"])
@admin_required
def quiz_new():
    if request.method == "GET":
        try:
            with get_db_connection() as conn, conn.cursor() as cur:
                values = _form_values()
                category_id = (request.args.get("category_id") or "").strip()
                if category_id.isdigit():
                    cur.execute(
                        "SELECT id FROM categories WHERE id=%s AND is_active=TRUE",
                        (int(category_id),),
                    )
                    if cur.fetchone():
                        values["category_id"] = int(category_id)
                return _render_form(cur, values, [])
        except Exception:
            current_app.logger.exception("Quiz form could not load.")
            return render_template("error.html"), 503

    if not _valid_csrf_token():
        return _csrf_rejected()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            categories = _category_options(cur)
            data, errors = quizzes.normalize_quiz_form(
                request.form, {row["id"] for row in categories}
            )
            if data["category_id"] is None:
                errors.append("Choose a course for this quiz.")
            if not errors:
                cur.execute("SELECT 1 FROM quizzes WHERE slug = %s", (data["slug"],))
                if cur.fetchone() is not None:
                    errors.append("That slug is already used by another quiz.")
            if errors:
                return _render_form(cur, _form_values(request.form), errors, None, 400)
            cur.execute(
                """INSERT INTO quizzes (slug, title, description, category_id, difficulty,
                status, questions_per_quiz, random_selection, shuffle_questions, shuffle_answers,
                time_limit_minutes, passing_score, max_attempts, available_from, available_until,
                mode, is_public, allow_retakes, show_correct_answers, show_explanations,
                enable_review)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                (
                    data["slug"],
                    data["title"],
                    data["description"],
                    data["category_id"],
                    data["difficulty"],
                    data["status"],
                    data["questions_per_quiz"],
                    data["random_selection"],
                    data["shuffle_questions"],
                    data["shuffle_answers"],
                    data["time_limit_minutes"],
                    data["passing_score"],
                    data["max_attempts"],
                    data["available_from"],
                    data["available_until"],
                    data["mode"],
                    data["is_public"],
                    data["allow_retakes"],
                    data["show_correct_answers"],
                    data["show_explanations"],
                    data["enable_review"],
                ),
            )
            new_id = cur.fetchone()["id"]
            if data["category_id"] is not None:
                cur.execute(
                    """UPDATE quizzes SET sort_order=(
                    SELECT COALESCE(MAX(sort_order),-1)+1 FROM quizzes
                    WHERE category_id=%s AND id<>%s) WHERE id=%s""",
                    (data["category_id"], new_id, new_id),
                )
        activity.record("create", "quiz", new_id, data["title"])
        flash(f"Quiz '{data['title']}' created. Add questions to it next.", "success")
        return redirect(url_for("admin_quizzes.quiz_questions", quiz_id=new_id))
    except Exception:
        current_app.logger.exception("Quiz could not be created.")
        return render_template("error.html"), 503


@admin_quizzes_bp.route("/<int:quiz_id>/edit", methods=["GET", "POST"])
@admin_required
def quiz_edit(quiz_id):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            quiz = _quiz_row(cur, quiz_id)
            if quiz is None:
                return "Quiz not found", 404
            if request.method == "GET":
                return _render_form(cur, _form_values(quiz=quiz), [], quiz_id)
            if not _valid_csrf_token():
                return _csrf_rejected()
            categories = _category_options(cur)
            data, errors = quizzes.normalize_quiz_form(
                request.form, {row["id"] for row in categories}
            )
            if data["category_id"] is None:
                errors.append("Choose a course for this quiz.")
            if not errors:
                cur.execute(
                    "SELECT 1 FROM quizzes WHERE slug = %s AND id <> %s",
                    (data["slug"], quiz_id),
                )
                if cur.fetchone() is not None:
                    errors.append("That slug is already used by another quiz.")
            if errors:
                return _render_form(
                    cur, _form_values(request.form), errors, quiz_id, 400
                )
            cur.execute(
                """UPDATE quizzes SET slug=%s, title=%s, description=%s, category_id=%s,
                difficulty=%s, status=%s, questions_per_quiz=%s, random_selection=%s,
                shuffle_questions=%s, shuffle_answers=%s, time_limit_minutes=%s, passing_score=%s,
                max_attempts=%s, available_from=%s, available_until=%s, mode=%s, is_public=%s,
                allow_retakes=%s, show_correct_answers=%s, show_explanations=%s,
                enable_review=%s, sort_order=%s, updated_at=CURRENT_TIMESTAMP
                WHERE id=%s""",
                (
                    data["slug"],
                    data["title"],
                    data["description"],
                    data["category_id"],
                    data["difficulty"],
                    data["status"],
                    data["questions_per_quiz"],
                    data["random_selection"],
                    data["shuffle_questions"],
                    data["shuffle_answers"],
                    data["time_limit_minutes"],
                    data["passing_score"],
                    data["max_attempts"],
                    data["available_from"],
                    data["available_until"],
                    data["mode"],
                    data["is_public"],
                    data["allow_retakes"],
                    data["show_correct_answers"],
                    data["show_explanations"],
                    data["enable_review"],
                    data["sort_order"],
                    quiz_id,
                ),
            )
        activity.record("update", "quiz", quiz_id, data["title"])
        flash(f"Quiz '{data['title']}' saved.", "success")
        return redirect(url_for("admin_quizzes.quiz_list"))
    except Exception:
        current_app.logger.exception("Quiz could not be saved.")
        return render_template("error.html"), 503


@admin_quizzes_bp.post("/<int:quiz_id>/status")
@admin_required
def quiz_status(quiz_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    action = (request.form.get("action") or "").strip().lower()
    mapping = {
        "publish": "published",
        "unpublish": "draft",
        "archive": "archived",
        "restore": "draft",
    }
    if action not in mapping:
        return "Unknown action.", 400
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            if action == "publish":
                cur.execute(
                    """SELECT COUNT(*)::int AS n FROM quiz_questions qq
                    JOIN questions q ON q.id=qq.question_id
                    WHERE qq.quiz_id=%s AND q.is_active=TRUE""",
                    (quiz_id,),
                )
                if cur.fetchone()["n"] < 1:
                    flash(
                        "Add at least one active question before publishing this quiz.",
                        "error",
                    )
                    return redirect(
                        url_for("admin_quizzes.quiz_questions", quiz_id=quiz_id)
                    )
            cur.execute(
                """UPDATE quizzes SET status=%s, updated_at=CURRENT_TIMESTAMP
                WHERE id=%s RETURNING title, status""",
                (mapping[action], quiz_id),
            )
            row = cur.fetchone()
            if row is None:
                flash(f"Quiz #{quiz_id} was not found.", "error")
            else:
                activity.record(
                    "update", "quiz", quiz_id, f"{row['title']}: {row['status']}"
                )
                flash(f"Quiz '{row['title']}' is now {row['status']}.", "success")
        return redirect(url_for("admin_quizzes.quiz_list"))
    except Exception:
        current_app.logger.exception("Quiz status could not change.")
        return render_template("error.html"), 503


@admin_quizzes_bp.post("/<int:quiz_id>/duplicate")
@admin_required
def quiz_duplicate(quiz_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            quiz = _quiz_row(cur, quiz_id)
            if quiz is None:
                flash(f"Quiz #{quiz_id} was not found.", "error")
                return redirect(url_for("admin_quizzes.quiz_list"))
            new_slug = _unique_slug(cur, f"{quiz['slug']}-copy")
            cur.execute(
                """INSERT INTO quizzes (slug, title, description, category_id, difficulty,
                status, questions_per_quiz, random_selection, shuffle_questions, shuffle_answers,
                time_limit_minutes, passing_score, max_attempts, available_from, available_until)
                VALUES (%s,%s,%s,%s,%s,'draft',%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                (
                    new_slug,
                    f"{quiz['title']} (copy)",
                    quiz["description"],
                    quiz["category_id"],
                    quiz["difficulty"],
                    quiz["questions_per_quiz"],
                    quiz["random_selection"],
                    quiz["shuffle_questions"],
                    quiz["shuffle_answers"],
                    quiz.get("time_limit_minutes"),
                    quiz.get("passing_score"),
                    quiz.get("max_attempts"),
                    quiz.get("available_from"),
                    quiz.get("available_until"),
                ),
            )
            new_id = cur.fetchone()["id"]
            cur.execute(
                """INSERT INTO quiz_questions (quiz_id, question_id, position)
                SELECT %s, question_id, position FROM quiz_questions WHERE quiz_id=%s""",
                (new_id, quiz_id),
            )
        flash(
            f"Duplicated as '{new_slug}' (draft). The original was not changed.",
            "success",
        )
        return redirect(url_for("admin_quizzes.quiz_edit", quiz_id=new_id))
    except Exception:
        current_app.logger.exception("Quiz could not be duplicated.")
        return render_template("error.html"), 503


@admin_quizzes_bp.post("/<int:quiz_id>/delete")
@admin_required
def quiz_delete(quiz_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    if request.form.get("confirm") != "delete":
        flash("Deleting a quiz needs the confirmation checkbox.", "error")
        return redirect(url_for("admin_quizzes.quiz_edit", quiz_id=quiz_id))
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            quiz = _quiz_row(cur, quiz_id)
            if quiz is None:
                flash(f"Quiz #{quiz_id} was not found.", "error")
                return redirect(url_for("admin_quizzes.quiz_list"))
            backup.create_backup(
                cur, reason="manual", label=f"Before deleting quiz {quiz['slug']}"
            )
            cur.execute("DELETE FROM quizzes WHERE id=%s", (quiz_id,))
        flash(
            f"Quiz '{quiz['title']}' deleted. Its questions are still in the question bank.",
            "success",
        )
        return redirect(url_for("admin_quizzes.quiz_list"))
    except Exception:
        current_app.logger.exception("Quiz could not be deleted.")
        return render_template("error.html"), 503


def _render_question_membership(cursor, quiz, errors=None, status=200):
    cursor.execute(
        """SELECT q.id, q.question_text, q.question_type, q.is_active,
        qq.position, c.name AS category_name
        FROM quiz_questions qq JOIN questions q ON q.id = qq.question_id
        LEFT JOIN categories c ON c.id = q.category_id
        WHERE qq.quiz_id = %s ORDER BY qq.position, q.id""",
        (quiz["id"],),
    )
    members = cursor.fetchall()
    cursor.execute(
        """SELECT q.id, q.question_text, q.question_type, c.name AS category_name
        FROM questions q LEFT JOIN categories c ON c.id = q.category_id
        WHERE q.is_active = TRUE
          AND NOT EXISTS (SELECT 1 FROM quiz_questions qq
                          WHERE qq.quiz_id = %s AND qq.question_id = q.id)
        ORDER BY c.name, q.id""",
        (quiz["id"],),
    )
    available = cursor.fetchall()
    return render_template(
        "admin_quiz_questions.html",
        quiz=quiz,
        members=members,
        available=available,
        errors=errors or [],
        active_page="quizzes",
    ), status


@admin_quizzes_bp.get("/<int:quiz_id>/questions")
@admin_required
def quiz_questions(quiz_id):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            quiz = _quiz_row(cur, quiz_id)
            if quiz is None:
                return "Quiz not found", 404
            return _render_question_membership(cur, quiz)
    except Exception:
        current_app.logger.exception("Quiz questions could not load.")
        return render_template("error.html"), 503


@admin_quizzes_bp.post("/<int:quiz_id>/questions/add")
@admin_required
def quiz_questions_add(quiz_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            quiz = _quiz_row(cur, quiz_id)
            if quiz is None:
                return "Quiz not found", 404
            added = 0
            if request.form.get("source") == "category" and quiz["category_id"]:
                cur.execute(
                    """INSERT INTO quiz_questions (quiz_id, question_id, position)
                    SELECT %s, q.id,
                           (SELECT COALESCE(MAX(position), -1) FROM quiz_questions WHERE quiz_id=%s)
                           + ROW_NUMBER() OVER (ORDER BY q.id)
                    FROM questions q
                    WHERE q.category_id = %s AND q.is_active = TRUE
                      AND NOT EXISTS (SELECT 1 FROM quiz_questions qq
                                      WHERE qq.quiz_id = %s AND qq.question_id = q.id)""",
                    (quiz_id, quiz_id, quiz["category_id"], quiz_id),
                )
                added = cur.rowcount
            else:
                try:
                    question_id = int(request.form.get("question_id", ""))
                except (TypeError, ValueError):
                    question_id = None
                if question_id is not None:
                    cur.execute(
                        """INSERT INTO quiz_questions (quiz_id, question_id, position)
                        VALUES (%s, %s,
                            (SELECT COALESCE(MAX(position), -1) + 1 FROM quiz_questions WHERE quiz_id=%s))
                        ON CONFLICT (quiz_id, question_id) DO NOTHING""",
                        (quiz_id, question_id, quiz_id),
                    )
                    added = cur.rowcount
            flash(f"{added} question(s) added to '{quiz['title']}'.", "success")
        return redirect(url_for("admin_quizzes.quiz_questions", quiz_id=quiz_id))
    except Exception:
        current_app.logger.exception("Questions could not be added to the quiz.")
        return render_template("error.html"), 503


@admin_quizzes_bp.post("/<int:quiz_id>/questions/<int:question_id>/remove")
@admin_required
def quiz_questions_remove(quiz_id, question_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "DELETE FROM quiz_questions WHERE quiz_id=%s AND question_id=%s",
                (quiz_id, question_id),
            )
        flash(
            "Question removed from this quiz. It stays in the question bank.", "success"
        )
        return redirect(url_for("admin_quizzes.quiz_questions", quiz_id=quiz_id))
    except Exception:
        current_app.logger.exception("Question could not be removed from the quiz.")
        return render_template("error.html"), 503


@admin_quizzes_bp.post("/<int:quiz_id>/questions/<int:question_id>/move")
@admin_required
def quiz_questions_move(quiz_id, question_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    direction = (request.form.get("direction") or "").strip().lower()
    if direction not in ("up", "down"):
        return "Unknown direction.", 400
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT question_id, position FROM quiz_questions
                WHERE quiz_id=%s ORDER BY position, question_id""",
                (quiz_id,),
            )
            rows = cur.fetchall()
            ids = [row["question_id"] for row in rows]
            if question_id not in ids:
                flash("That question is not part of this quiz.", "error")
                return redirect(
                    url_for("admin_quizzes.quiz_questions", quiz_id=quiz_id)
                )
            index = ids.index(question_id)
            swap_with = index - 1 if direction == "up" else index + 1
            if 0 <= swap_with < len(ids):
                ids[index], ids[swap_with] = ids[swap_with], ids[index]
                for position, qid in enumerate(ids):
                    cur.execute(
                        """UPDATE quiz_questions SET position=%s
                        WHERE quiz_id=%s AND question_id=%s""",
                        (position, quiz_id, qid),
                    )
        return redirect(url_for("admin_quizzes.quiz_questions", quiz_id=quiz_id))
    except Exception:
        current_app.logger.exception("Question order could not change.")
        return render_template("error.html"), 503


@admin_quizzes_bp.get("/<int:quiz_id>/export")
@admin_required
def quiz_export(quiz_id):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            quiz = _quiz_row(cur, quiz_id)
            if quiz is None:
                return "Quiz not found", 404
            rows = quizzes.fetch_quiz_questions(cur, quiz_id)
        payload = quizzes.export_quiz_payload(quiz, rows)
        body = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        safe = re.sub(r"[^a-z0-9-]+", "-", quiz["slug"]).strip("-") or f"quiz-{quiz_id}"
        return Response(
            body,
            mimetype="application/json",
            headers={"Content-Disposition": f'attachment; filename="quiz-{safe}.json"'},
        )
    except Exception:
        current_app.logger.exception("Quiz export failed.")
        return render_template("error.html"), 503


@admin_quizzes_bp.get("/<int:quiz_id>/preview")
@admin_required
def quiz_preview(quiz_id):
    """Read-only preview of a quiz before it is published."""
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            quiz = _quiz_row(cur, quiz_id)
            if quiz is None:
                return "Quiz not found", 404
            questions = quizzes.fetch_quiz_questions(cur, quiz_id)
        return render_template(
            "admin_quiz_preview.html",
            quiz=quiz,
            questions=questions,
            active_page="courses",
        )
    except Exception:
        current_app.logger.exception("Quiz preview could not load.")
        return render_template("error.html"), 503
