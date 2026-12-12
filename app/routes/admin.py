"""Administration area: dynamic quiz management for signed-in administrators.

Sign-in is a real account in the `users` table with the admin role (see app/auth.py).
Every route in this blueprint requires that role.
"""

import hmac
import json

from flask import (
    Blueprint,
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app import activity, admin_content, auth, backup, settings, versions
from app.db import get_db_connection

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

admin_required = auth.admin_required

BLANK_QUESTION_VALUES = {
    "category_id": "",
    "question_text": "",
    "question_type": "mcq",
    "scenario_context": "",
    "explanation": "",
    "options": [""] * admin_content.MAX_OPTIONS,
    "correct_option": "",
    "correct_options": [],
    "accepted_answers": "",
    "match_pairs": "",
    "is_active": True,
}


@admin_bp.after_request
def _no_store(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


@admin_bp.before_request
def _allow_larger_import_body():
    """JSON imports may exceed the application-wide 64 KB form limit."""
    if request.endpoint in ("admin.content_import", "admin.content_import_apply"):
        try:
            request.max_content_length = admin_content.MAX_IMPORT_BYTES
        except (AttributeError, TypeError):  # pragma: no cover - older Werkzeug
            current_app.logger.warning(
                "Per-request upload limit is not supported by this Werkzeug version."
            )


def _security_notice():
    """A warning for the admin shell while a demo password is still in use."""
    user = auth.current_user()
    if auth.demo_password_still_in_use(user):
        return (
            "This administrator account still uses its initial demo password. "
            "Change it on the account page before handing the site over."
        )
    return None


def _valid_csrf_token():
    supplied = request.form.get("_csrf_token", "")
    expected = session.get("_csrf_token", "")
    return bool(supplied and expected and hmac.compare_digest(supplied, expected))


def _csrf_rejected():
    return "Invalid or expired form token. Reload the page and try again.", 400


# Session handling
@admin_bp.get("/login")
def login():
    """Old bookmarked address: the shared PIN is gone, sign-in is a real account."""
    if auth.current_user() is not None:
        return redirect(url_for("admin.dashboard"))
    return redirect(url_for("auth.login", next=url_for("admin.dashboard")))


@admin_bp.post("/logout")
@admin_required
def logout():
    if not _valid_csrf_token():
        return _csrf_rejected()
    auth.sign_out()
    flash("Signed out of the admin area.", "success")
    return redirect(url_for("auth.login"))


# Dashboard
@admin_bp.get("")
@admin_bp.get("/")
@admin_required
def dashboard():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("""SELECT
                (SELECT COUNT(*)::int FROM questions) AS questions_total,
                (SELECT COUNT(*)::int FROM questions WHERE is_active=TRUE) AS questions_active,
                (SELECT COUNT(*)::int FROM categories) AS categories_total,
                (SELECT COUNT(*)::int FROM categories WHERE is_active=TRUE) AS categories_active,
                (SELECT COUNT(*)::int FROM awareness_modules) AS modules_total,
                (SELECT COUNT(*)::int FROM awareness_modules WHERE is_active=TRUE) AS modules_active,
                (SELECT COUNT(*)::int FROM quizzes WHERE status='published') AS quizzes_published,
                (SELECT COUNT(*)::int FROM quiz_results) AS attempts_total,
                (SELECT COUNT(*)::int FROM question_feedback WHERE status = 'open') AS feedback_open""")
            counts = cur.fetchone()
            question_limit = settings.questions_per_quiz(cur)
            recent_activity = activity.recent(cur, 10)
        return render_template(
            "admin_dashboard.html",
            counts=counts,
            question_limit=question_limit,
            recent_activity=recent_activity,
            security_notice=_security_notice(),
            active_page="dashboard",
        )
    except Exception:
        current_app.logger.exception("Admin dashboard could not load.")
        return render_template("error.html"), 503


@admin_bp.get("/activity")
@admin_required
def activity_log():
    entity = (request.args.get("entity") or "").strip()
    username = (request.args.get("username") or "").strip()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            rows = activity.search(cur, entity or None, username or None)
            cur.execute("SELECT DISTINCT entity FROM activity_log ORDER BY entity")
            entities = [row["entity"] for row in cur.fetchall()]
        return render_template(
            "admin_activity.html",
            entries=rows,
            entities=entities,
            entity_filter=entity,
            username_filter=username,
            active_page="activity",
        )
    except Exception:
        current_app.logger.exception("The activity log could not load.")
        return render_template("error.html"), 503


@admin_bp.get("/analytics")
@admin_required
def analytics():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("""SELECT COUNT(*)::int AS attempts,
                COUNT(*) FILTER (WHERE user_id IS NOT NULL)::int AS signed_in,
                COALESCE(ROUND(AVG(score_percent)), 0)::int AS average,
                COUNT(*) FILTER (WHERE passed)::int AS passed,
                COUNT(*) FILTER (WHERE passed IS NOT NULL)::int AS graded
                FROM quiz_results""")
            totals = cur.fetchone()
            cur.execute("""SELECT z.title, COUNT(r.id)::int AS attempts,
                COALESCE(ROUND(AVG(r.score_percent)), 0)::int AS average,
                COUNT(*) FILTER (WHERE r.passed)::int AS passed
                FROM quiz_results r JOIN quizzes z ON z.id = r.quiz_id
                GROUP BY z.title ORDER BY attempts DESC, z.title LIMIT 25""")
            per_quiz = cur.fetchall()
            cur.execute("""SELECT date_trunc('day', submitted_at)::date AS day, COUNT(*)::int AS attempts,
                COALESCE(ROUND(AVG(score_percent)), 0)::int AS average
                FROM quiz_results WHERE submitted_at >= CURRENT_DATE - INTERVAL '13 days'
                GROUP BY 1 ORDER BY 1 DESC""")
            per_day = cur.fetchall()
            cur.execute("""SELECT u.username, u.display_name, COUNT(r.id)::int AS attempts,
                MAX(r.score_percent)::int AS best, COALESCE(ROUND(AVG(r.score_percent)), 0)::int AS average
                FROM quiz_results r JOIN users u ON u.id = r.user_id
                GROUP BY u.id, u.username, u.display_name
                ORDER BY best DESC, average DESC, attempts DESC LIMIT 25""")
            leaders = cur.fetchall()
        return render_template(
            "admin_analytics.html",
            totals=totals,
            per_quiz=per_quiz,
            per_day=per_day,
            leaders=leaders,
            active_page="analytics",
        )
    except Exception:
        current_app.logger.exception("Analytics could not load.")
        return render_template("error.html"), 503


@admin_bp.get("/feedback")
@admin_required
def feedback_list():
    status = (request.args.get("status") or "open").strip().lower()
    if status not in ("open", "resolved", "all"):
        status = "open"
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            where = "" if status == "all" else "WHERE f.status = %s"
            params = () if status == "all" else (status,)
            cur.execute(
                f"""SELECT f.id, f.created_at, f.message, f.status, f.resolved_at,
                f.question_id, q.question_text, u.username AS reporter
                FROM question_feedback f
                JOIN questions q ON q.id = f.question_id
                LEFT JOIN users u ON u.id = f.user_id
                {where} ORDER BY f.id DESC LIMIT 200""",
                params,
            )
            rows = cur.fetchall()
            cur.execute(
                "SELECT COUNT(*)::int AS n FROM question_feedback WHERE status = 'open'"
            )
            open_count = cur.fetchone()["n"]
        return render_template(
            "admin_feedback.html",
            reports=rows,
            status_filter=status,
            open_count=open_count,
            active_page="feedback",
        )
    except Exception:
        current_app.logger.exception("Feedback could not load.")
        return render_template("error.html"), 503


@admin_bp.post("/feedback/<int:feedback_id>/resolve")
@admin_required
def feedback_resolve(feedback_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    me = auth.current_user()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """UPDATE question_feedback SET status = 'resolved',
                resolved_at = CURRENT_TIMESTAMP, resolved_by = %s
                WHERE id = %s AND status = 'open' RETURNING id""",
                (me["id"], feedback_id),
            )
            if cur.fetchone() is None:
                flash(
                    f"Feedback #{feedback_id} was already resolved or does not exist.",
                    "error",
                )
            else:
                activity.record("update", "feedback", feedback_id, "marked resolved")
                flash(f"Feedback #{feedback_id} marked resolved.", "success")
        return redirect(url_for("admin.feedback_list"))
    except Exception:
        current_app.logger.exception("Feedback could not be updated.")
        return render_template("error.html"), 503


# Categories
def _category_rows(cursor):
    cursor.execute("""SELECT c.id, c.name, c.slug, c.description, c.is_active,
        COUNT(q.id)::int AS question_count,
        COUNT(q.id) FILTER (WHERE q.is_active)::int AS active_question_count,
        (SELECT COUNT(*)::int FROM awareness_modules m WHERE m.course_id=c.id) AS lesson_count,
        (SELECT COUNT(*)::int FROM quizzes z WHERE z.category_id=c.id) AS quiz_count
        FROM categories c LEFT JOIN questions q ON q.category_id = c.id
        GROUP BY c.id ORDER BY c.name""")
    return cursor.fetchall()


@admin_bp.get("/categories")
@admin_required
def categories():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            rows = _category_rows(cur)
        return render_template(
            "admin_categories.html",
            categories=rows,
            active_page="categories",
            security_notice=_security_notice(),
        )
    except Exception:
        current_app.logger.exception("Admin categories could not load.")
        return render_template("error.html"), 503


@admin_bp.post("/categories/new")
@admin_required
def category_create():
    if not _valid_csrf_token():
        return _csrf_rejected()
    data, errors = admin_content.normalize_category_form(request.form)
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            if not errors:
                cur.execute(
                    """INSERT INTO categories (name, slug, description, is_active)
                    VALUES (%s, %s, %s, %s) RETURNING id""",
                    (
                        data["name"],
                        data["slug"],
                        data["description"],
                        data["is_active"],
                    ),
                )
                new_id = cur.fetchone()["id"]
                flash(f"Category '{data['name']}' created (id {new_id}).", "success")
                return redirect(url_for("admin.categories"))
            rows = _category_rows(cur)
        return render_template(
            "admin_categories.html",
            categories=rows,
            errors=errors,
            draft=data,
            active_page="categories",
            security_notice=_security_notice(),
        ), 400
    except Exception as exc:
        if _is_unique_violation(exc):
            return _category_error_page(
                "That category name or slug already exists. Pick a different one.",
                request.form,
                "categories",
            )
        current_app.logger.exception("Category could not be created.")
        return render_template("error.html"), 503


@admin_bp.post("/categories/<int:category_id>/edit")
@admin_required
def category_update(category_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    data, errors = admin_content.normalize_category_form(request.form)
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            if not errors:
                cur.execute(
                    """UPDATE categories SET name=%s, slug=%s, description=%s, is_active=%s
                    WHERE id=%s RETURNING id""",
                    (
                        data["name"],
                        data["slug"],
                        data["description"],
                        data["is_active"],
                        category_id,
                    ),
                )
                if cur.fetchone() is None:
                    flash(f"Category #{category_id} was not found.", "error")
                else:
                    flash(f"Category '{data['name']}' saved.", "success")
                return redirect(url_for("admin.categories"))
            rows = _category_rows(cur)
        return render_template(
            "admin_categories.html",
            categories=rows,
            errors=errors,
            draft=data,
            active_page="categories",
            security_notice=_security_notice(),
        ), 400
    except Exception as exc:
        if _is_unique_violation(exc):
            return _category_error_page(
                "Another category already uses that name or slug.",
                request.form,
                "categories",
            )
        current_app.logger.exception("Category could not be updated.")
        return render_template("error.html"), 503


@admin_bp.post("/categories/<int:category_id>/toggle")
@admin_required
def category_toggle(category_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """UPDATE categories SET is_active = NOT is_active
                WHERE id=%s RETURNING is_active, name""",
                (category_id,),
            )
            row = cur.fetchone()
        if row is None:
            flash(f"Category #{category_id} was not found.", "error")
        else:
            state = "enabled" if row["is_active"] else "disabled"
            flash(f"Category '{row['name']}' {state}.", "success")
        return redirect(url_for("admin.categories"))
    except Exception:
        current_app.logger.exception("Category state could not change.")
        return render_template("error.html"), 503


def _category_error_page(message, form, page):
    errors = [message]
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            rows = _category_rows(cur)
        return render_template(
            "admin_categories.html",
            categories=rows,
            errors=errors,
            draft={
                "name": form.get("name", ""),
                "slug": form.get("slug", ""),
                "description": form.get("description", ""),
                "is_active": form.get("is_active") == "1",
            },
            active_page="categories",
            security_notice=_security_notice(),
        ), 400
    except Exception:
        current_app.logger.exception("Category list could not load after a conflict.")
        return render_template("error.html"), 503


def _is_unique_violation(exc):
    # Avoid importing psycopg errors at module import time so the blueprint can
    # be imported in environments where only the unit tests run.
    return exc.__class__.__name__ in (
        "UniqueViolation",
    ) or "duplicate key value" in str(exc)


# Questions
def _question_values(row, tags=None):
    options = row["options"]
    if isinstance(options, str):
        options = json.loads(options)
    options = [str(option) for option in options]
    options += [""] * (admin_content.MAX_OPTIONS - len(options))
    return {
        "id": row["id"],
        "category_id": row["category_id"],
        "question_text": row["question_text"],
        "question_type": row["question_type"],
        "scenario_context": row["scenario_context"] or "",
        "explanation": row["explanation"],
        "options": options,
        "correct_option": row["correct_option"],
        "correct_options": list(row["correct_options"] or [row["correct_option"]]),
        "is_active": bool(row["is_active"]),
        "difficulty": row["difficulty"],
        "points": row["points"],
        "topic": row["topic"] or "",
        "tags": ", ".join(tags or []),
        "accepted_answers": "\n".join(row.get("accepted_answers") or []),
        "match_pairs": "\n".join(
            f"{pair['left']} | {pair['right']}"
            for pair in (row.get("match_pairs") or [])
        ),
    }


def _save_tags(cursor, question_id, tags):
    cursor.execute("DELETE FROM question_tags WHERE question_id=%s", (question_id,))
    for name in tags:
        cursor.execute(
            """INSERT INTO tags (name, slug) VALUES (%s, %s)
            ON CONFLICT (slug) DO UPDATE SET name = tags.name RETURNING id""",
            (name, admin_content.slugify(name)),
        )
        tag_id = cursor.fetchone()["id"]
        cursor.execute(
            """INSERT INTO question_tags (question_id, tag_id) VALUES (%s, %s)
            ON CONFLICT DO NOTHING""",
            (question_id, tag_id),
        )


def _tags_for(cursor, question_id):
    cursor.execute(
        """SELECT t.name FROM question_tags qt JOIN tags t ON t.id = qt.tag_id
        WHERE qt.question_id=%s ORDER BY t.name""",
        (question_id,),
    )
    return [row["name"] for row in cursor.fetchall()]


def _values_from_form(form):
    options = []
    for index in range(admin_content.MAX_OPTIONS):
        options.append(form.get(f"option_{index}", ""))
    return {
        "category_id": form.get("category_id", ""),
        "question_text": form.get("question_text", ""),
        "question_type": form.get("question_type", "mcq"),
        "scenario_context": form.get("scenario_context", ""),
        "explanation": form.get("explanation", ""),
        "options": options,
        "correct_option": form.get("correct_option", ""),
        "is_active": form.get("is_active") == "1",
        "difficulty": form.get("difficulty", "beginner"),
        "points": form.get("points", "1"),
        "topic": form.get("topic", ""),
        "tags": form.get("tags", ""),
        "accepted_answers": form.get("accepted_answers", ""),
        "match_pairs": form.get("match_pairs", ""),
    }


@admin_bp.get("/questions")
@admin_required
def questions():
    status_filter = (request.args.get("status") or "all").strip().lower()
    if status_filter not in ("all", "active", "inactive"):
        status_filter = "all"
    term = (request.args.get("q") or "").strip()[:100]
    category_param = request.args.get("category", "").strip()
    category_filter = int(category_param) if category_param.isdigit() else None
    difficulty_filter = (request.args.get("difficulty") or "").strip().lower()
    if difficulty_filter not in admin_content.DIFFICULTIES:
        difficulty_filter = ""
    tag_filter = (request.args.get("tag") or "").strip()[: admin_content.MAX_TAG_LENGTH]

    clauses = []
    params = []
    if status_filter == "active":
        clauses.append("q.is_active = TRUE")
    elif status_filter == "inactive":
        clauses.append("q.is_active = FALSE")
    if category_filter is not None:
        clauses.append("q.category_id = %s")
        params.append(category_filter)
    if difficulty_filter:
        clauses.append("q.difficulty = %s")
        params.append(difficulty_filter)
    if term:
        clauses.append("q.question_text ILIKE %s")
        params.append(f"%{term}%")
    if tag_filter:
        clauses.append("""EXISTS (SELECT 1 FROM question_tags qt JOIN tags t ON t.id = qt.tag_id
            WHERE qt.question_id = q.id AND t.slug = %s)""")
        params.append(tag_filter)
    where_clause = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                f"""SELECT q.id, q.question_text, q.question_type, q.is_active,
                q.difficulty, q.points, q.topic,
                q.correct_option, jsonb_array_length(q.options) AS option_count,
                c.name AS category_name,
                (SELECT count(*) FROM quiz_questions qq WHERE qq.question_id = q.id) AS quiz_count,
                (SELECT string_agg(t.name, ', ' ORDER BY t.name) FROM question_tags qt
                    JOIN tags t ON t.id = qt.tag_id WHERE qt.question_id = q.id) AS tag_names
                FROM questions q LEFT JOIN categories c ON c.id = q.category_id
                {where_clause} ORDER BY q.id""",
                params,
            )
            rows = cur.fetchall()
            cur.execute("SELECT id, name FROM categories ORDER BY name")
            category_options = cur.fetchall()
            cur.execute("SELECT name, slug FROM tags ORDER BY name")
            tag_options = cur.fetchall()
        return render_template(
            "admin_questions.html",
            questions=rows,
            categories=category_options,
            tags=tag_options,
            status_filter=status_filter,
            term=term,
            category_filter=category_filter,
            difficulty_filter=difficulty_filter,
            tag_filter=tag_filter,
            active_page="questions",
            security_notice=_security_notice(),
        )
    except Exception:
        current_app.logger.exception("Admin question list could not load.")
        return render_template("error.html"), 503


@admin_bp.route("/questions/new", methods=["GET", "POST"])
@admin_required
def question_new():
    if request.method == "GET":
        return _question_form_page(
            dict(BLANK_QUESTION_VALUES, options=[""] * admin_content.MAX_OPTIONS), []
        )
    if not _valid_csrf_token():
        return _csrf_rejected()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT id, name FROM categories ORDER BY name")
            category_options = cur.fetchall()
            valid_ids = {row["id"] for row in category_options}
            data, errors = admin_content.normalize_question_form(
                request.form, valid_ids
            )
            if errors:
                return _render_question_form(
                    category_options, _values_from_form(request.form), errors, 400
                )
            cur.execute(
                """INSERT INTO questions (category_id, question_text, options, correct_option,
                correct_options, accepted_answers, match_pairs, correct_order, explanation,
                question_type, scenario_context, is_active, difficulty, points, topic)
                VALUES (%s, %s, %s::jsonb, %s, %s, %s, %s::jsonb, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id""",
                (
                    data["category_id"],
                    data["question_text"],
                    json.dumps(data["options"]),
                    data["correct_option"],
                    data["correct_options"],
                    data["accepted_answers"] or None,
                    json.dumps(data["match_pairs"]) if data["match_pairs"] else None,
                    data["correct_order"] or None,
                    data["explanation"],
                    data["question_type"],
                    data["scenario_context"],
                    data["is_active"],
                    data["difficulty"],
                    data["points"],
                    data["topic"] or None,
                ),
            )
            new_id = cur.fetchone()["id"]
            _save_tags(cur, new_id, data["tags"])
            quiz_id = settings.coerce_int(request.form.get("quiz_id"))
            if quiz_id:
                cur.execute(
                    """INSERT INTO quiz_questions (quiz_id, question_id, position)
                    VALUES (%s, %s, (SELECT COALESCE(MAX(position), -1) + 1
                                     FROM quiz_questions WHERE quiz_id=%s))
                    ON CONFLICT (quiz_id, question_id) DO NOTHING""",
                    (quiz_id, new_id, quiz_id),
                )
                flash(f"Question #{new_id} created and added to the quiz.", "success")
                return redirect(
                    url_for("admin_quizzes.quiz_questions", quiz_id=quiz_id)
                )
        flash(f"Question #{new_id} created.", "success")
        return redirect(url_for("admin.questions"))
    except Exception:
        current_app.logger.exception("Question could not be created.")
        return render_template("error.html"), 503


@admin_bp.route("/questions/<int:question_id>/edit", methods=["GET", "POST"])
@admin_required
def question_edit(question_id):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT id, category_id, question_text, options, correct_option,
                correct_options, accepted_answers, match_pairs, correct_order, explanation,
                question_type, scenario_context, is_active, difficulty, points, topic
                FROM questions WHERE id=%s""",
                (question_id,),
            )
            row = cur.fetchone()
            if row is None:
                return "Question not found", 404
            cur.execute("SELECT id, name FROM categories ORDER BY name")
            category_options = cur.fetchall()
            cur.execute(
                "SELECT COUNT(*)::int AS n FROM quiz_questions WHERE question_id=%s",
                (question_id,),
            )
            quiz_usage = cur.fetchone()["n"]
            if request.method == "GET":
                return _render_question_form(
                    category_options,
                    _question_values(row, _tags_for(cur, question_id)),
                    [],
                    200,
                    question_id,
                    quiz_usage,
                )
            if not _valid_csrf_token():
                return _csrf_rejected()
            valid_ids = {item["id"] for item in category_options}
            data, errors = admin_content.normalize_question_form(
                request.form, valid_ids
            )
            if errors:
                return _render_question_form(
                    category_options,
                    _values_from_form(request.form),
                    errors,
                    400,
                    question_id,
                    quiz_usage,
                )
            versions.capture(cur, question_id, "edited in the admin form")
            cur.execute(
                """UPDATE questions SET category_id=%s, question_text=%s, options=%s::jsonb,
                correct_option=%s, correct_options=%s, accepted_answers=%s, match_pairs=%s::jsonb,
                correct_order=%s, explanation=%s, question_type=%s, scenario_context=%s,
                is_active=%s, difficulty=%s, points=%s, topic=%s WHERE id=%s RETURNING id""",
                (
                    data["category_id"],
                    data["question_text"],
                    json.dumps(data["options"]),
                    data["correct_option"],
                    data["correct_options"],
                    data["accepted_answers"] or None,
                    json.dumps(data["match_pairs"]) if data["match_pairs"] else None,
                    data["correct_order"] or None,
                    data["explanation"],
                    data["question_type"],
                    data["scenario_context"],
                    data["is_active"],
                    data["difficulty"],
                    data["points"],
                    data["topic"] or None,
                    question_id,
                ),
            )
            cur.fetchone()
            _save_tags(cur, question_id, data["tags"])
        flash(f"Question #{question_id} saved.", "success")
        return redirect(url_for("admin.questions"))
    except Exception:
        current_app.logger.exception("Question could not be updated.")
        return render_template("error.html"), 503


@admin_bp.post("/questions/<int:question_id>/toggle")
@admin_required
def question_toggle(question_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE questions SET is_active = NOT is_active WHERE id=%s RETURNING is_active",
                (question_id,),
            )
            row = cur.fetchone()
        if row is None:
            flash(f"Question #{question_id} was not found.", "error")
        else:
            activity.record(
                "update",
                "question",
                question_id,
                f"{'enabled' if row['is_active'] else 'disabled'}",
            )
            flash(
                f"Question #{question_id} is now {'active' if row['is_active'] else 'inactive'}.",
                "success",
            )
        return redirect(url_for("admin.questions"))
    except Exception:
        current_app.logger.exception("Question state could not change.")
        return render_template("error.html"), 503


def _copy_question_text(text):
    """A duplicated question is marked as a copy so the bank never shows two identical rows."""
    suffix = " (copy)"
    text = (text or "").strip()
    if not text:
        return "Untitled question" + suffix
    if text.endswith(suffix):
        return text
    return text[:480] + suffix


@admin_bp.post("/questions/<int:question_id>/duplicate")
@admin_required
def question_duplicate(question_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT id, category_id, question_text, options, correct_option,
                correct_options, accepted_answers, match_pairs, correct_order, explanation,
                question_type, scenario_context, is_active, difficulty, points, topic
                FROM questions WHERE id=%s""",
                (question_id,),
            )
            row = cur.fetchone()
            if row is None:
                flash(f"Question #{question_id} was not found.", "error")
                return redirect(url_for("admin.questions"))
            cur.execute(
                """INSERT INTO questions (category_id, question_text, options, correct_option,
                correct_options, accepted_answers, match_pairs, correct_order, explanation,
                question_type, scenario_context, is_active, difficulty, points, topic)
                VALUES (%s, %s, %s::jsonb, %s, %s, %s, %s::jsonb, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id""",
                (
                    row["category_id"],
                    _copy_question_text(row["question_text"]),
                    json.dumps(row["options"]),
                    row["correct_option"],
                    row["correct_options"],
                    row["accepted_answers"],
                    json.dumps(row["match_pairs"]) if row["match_pairs"] else None,
                    row["correct_order"],
                    row["explanation"],
                    row["question_type"],
                    row["scenario_context"],
                    row["is_active"],
                    row["difficulty"],
                    row["points"],
                    row["topic"],
                ),
            )
            new_id = cur.fetchone()["id"]
            _save_tags(cur, new_id, _tags_for(cur, question_id))
        activity.record("duplicate", "question", new_id, f"copied from #{question_id}")
        flash(
            f"Question #{question_id} copied to #{new_id}. The copy is independent: edit it and "
            "swap it into a quiz without touching the original.",
            "success",
        )
        return redirect(url_for("admin.question_edit", question_id=new_id))
    except Exception:
        current_app.logger.exception("Question could not be duplicated.")
        return render_template("error.html"), 503


@admin_bp.get("/questions/<int:question_id>/history")
@admin_required
def question_history(question_id):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id, question_text FROM questions WHERE id=%s", (question_id,)
            )
            question = cur.fetchone()
            if question is None:
                return "Question not found", 404
            entries = versions.history(cur, question_id)
        return render_template(
            "admin_question_history.html",
            question=question,
            entries=entries,
            active_page="questions",
        )
    except Exception:
        current_app.logger.exception("Question history could not load.")
        return render_template("error.html"), 503


@admin_bp.post("/questions/<int:question_id>/history/<int:version>/restore")
@admin_required
def question_restore(question_id, version):
    if not _valid_csrf_token():
        return _csrf_rejected()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            # Keep the current state too, so a restore is itself reversible.
            versions.capture(
                cur, question_id, f"state before restoring version {version}"
            )
            if not versions.restore(cur, question_id, version):
                flash(
                    f"Version {version} of question #{question_id} was not found.",
                    "error",
                )
                return redirect(
                    url_for("admin.question_history", question_id=question_id)
                )
        activity.record(
            "restore", "question", question_id, f"restored version {version}"
        )
        flash(f"Question #{question_id} restored to version {version}.", "success")
        return redirect(url_for("admin.question_edit", question_id=question_id))
    except Exception:
        current_app.logger.exception("Question version could not be restored.")
        return render_template("error.html"), 503


@admin_bp.post("/questions/<int:question_id>/delete")
@admin_required
def question_delete(question_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*)::int AS used FROM result_answers WHERE question_id=%s",
                (question_id,),
            )
            used = cur.fetchone()["used"]
            if used:
                flash(
                    f"Question #{question_id} appears in {used} saved attempt(s), so it cannot be "
                    "deleted without breaking those results. Disable it instead.",
                    "error",
                )
                return redirect(url_for("admin.questions"))
            cur.execute(
                "DELETE FROM questions WHERE id=%s RETURNING id", (question_id,)
            )
            deleted = cur.fetchone()
        if deleted is None:
            flash(f"Question #{question_id} was not found.", "error")
        else:
            activity.record("delete", "question", question_id, "question deleted")
            flash(f"Question #{question_id} deleted.", "success")
        return redirect(url_for("admin.questions"))
    except Exception:
        current_app.logger.exception("Question could not be deleted.")
        return render_template("error.html"), 503


def _render_question_form(
    category_options, values, errors, status=200, question_id=None, quiz_usage=0
):
    return render_template(
        "admin_question_form.html",
        categories=category_options,
        values=values,
        errors=errors,
        question_id=question_id,
        option_count=admin_content.MAX_OPTIONS,
        quiz_usage=quiz_usage,
        active_page="questions",
        security_notice=_security_notice(),
    ), status


def _question_form_page(values, errors, status=200, question_id=None):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT id, name FROM categories ORDER BY name")
            category_options = cur.fetchall()
        return _render_question_form(
            category_options, values, errors, status, question_id
        )
    except Exception:
        current_app.logger.exception("Question form could not load.")
        return render_template("error.html"), 503


# Academy modules
@admin_bp.get("/modules")
@admin_required
def modules():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("""SELECT m.id, m.title, m.category, m.summary, m.is_active,
                m.sort_order, c.name AS course_name
                FROM awareness_modules m
                LEFT JOIN categories c ON c.id=m.course_id
                ORDER BY c.name, m.sort_order, m.id""")
            rows = cur.fetchall()
        return render_template(
            "admin_modules.html",
            modules=rows,
            active_page="modules",
            security_notice=_security_notice(),
        )
    except Exception:
        current_app.logger.exception("Admin module list could not load.")
        return render_template("error.html"), 503


@admin_bp.route("/modules/new", methods=["GET", "POST"])
@admin_required
def module_new():
    if request.method == "GET":
        try:
            with get_db_connection() as conn, conn.cursor() as cur:
                cur.execute(
                    "SELECT id,name FROM categories WHERE is_active=TRUE ORDER BY name"
                )
                course_options = cur.fetchall()
            values = _blank_module_values()
            values["course_id"] = request.args.get("course_id", "")
            return render_template(
                "admin_module_form.html",
                values=values,
                errors=[],
                module_id=None,
                course_options=course_options,
                active_page="courses",
                security_notice=_security_notice(),
            )
        except Exception:
            current_app.logger.exception("Course options could not load.")
            return render_template("error.html"), 503
    if not _valid_csrf_token():
        return _csrf_rejected()
    data, errors = admin_content.normalize_module_form(request.form)
    course_id_raw = (request.form.get("course_id") or "").strip()
    course_id = int(course_id_raw) if course_id_raw.isdigit() else None
    if course_id is None:
        errors.append("Choose a course for this lesson.")
    else:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM categories WHERE id=%s AND is_active=TRUE", (course_id,)
            )
            if cur.fetchone() is None:
                errors.append("Choose an active course.")
    sort_order_raw = (request.form.get("sort_order") or "").strip()
    sort_order = int(sort_order_raw) if sort_order_raw.isdigit() else None
    if sort_order_raw and (sort_order is None or sort_order > 10000):
        errors.append("Display order must be a whole number between 0 and 10000.")
    if errors:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id,name FROM categories WHERE is_active=TRUE ORDER BY name"
            )
            course_options = cur.fetchall()
        values = _values_from_module_form(request.form)
        values["course_id"] = course_id_raw
        return render_template(
            "admin_module_form.html",
            values=values,
            errors=errors,
            module_id=None,
            course_options=course_options,
            active_page="courses",
            security_notice=_security_notice(),
        ), 400
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM awareness_modules"
            )
            module_id = cur.fetchone()["next_id"]
            content = admin_content.module_content(module_id, data)
            if sort_order_raw == "":
                cur.execute(
                    "SELECT COALESCE(MAX(sort_order),-1)+1 AS next_order FROM awareness_modules WHERE course_id=%s",
                    (course_id,),
                )
                sort_order = cur.fetchone()["next_order"]
            cur.execute(
                """INSERT INTO awareness_modules
                (id,title,category,summary,content_json,is_active,course_id,sort_order)
                VALUES (%s,%s,%s,%s,%s::jsonb,%s,%s,%s)""",
                (
                    module_id,
                    data["title"],
                    data["category"],
                    data["summary"],
                    json.dumps(content),
                    data["is_active"],
                    course_id,
                    sort_order,
                ),
            )
        flash(f"Module {module_id} created.", "success")
        return redirect(url_for("admin.course_detail", course_id=course_id))
    except Exception:
        current_app.logger.exception("Module could not be created.")
        return render_template("error.html"), 503


@admin_bp.route("/modules/<int:module_id>/edit", methods=["GET", "POST"])
@admin_required
def module_edit(module_id):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT id,title,category,summary,content_json,is_active,course_id,sort_order
                FROM awareness_modules WHERE id=%s""",
                (module_id,),
            )
            row = cur.fetchone()
            if row is None:
                return "Learning module not found", 404
            if request.method == "GET":
                cur.execute(
                    "SELECT id,name FROM categories WHERE is_active=TRUE ORDER BY name"
                )
                course_options = cur.fetchall()
                return render_template(
                    "admin_module_form.html",
                    values=_module_values(row),
                    errors=[],
                    module_id=module_id,
                    course_options=course_options,
                    active_page="courses",
                    security_notice=_security_notice(),
                )
            if not _valid_csrf_token():
                return _csrf_rejected()
            data, errors = admin_content.normalize_module_form(request.form)
            course_id_raw = (request.form.get("course_id") or "").strip()
            course_id = int(course_id_raw) if course_id_raw.isdigit() else None
            if course_id is None:
                errors.append("Choose a course for this lesson.")
            else:
                cur.execute(
                    "SELECT 1 FROM categories WHERE id=%s AND is_active=TRUE",
                    (course_id,),
                )
                if cur.fetchone() is None:
                    errors.append("Choose an active course.")
            sort_order_raw = (request.form.get("sort_order") or "").strip()
            sort_order = (
                int(sort_order_raw)
                if sort_order_raw.isdigit()
                else row.get("sort_order", 0)
            )
            if sort_order_raw and (not sort_order_raw.isdigit() or sort_order > 10000):
                errors.append(
                    "Display order must be a whole number between 0 and 10000."
                )
            cur.execute(
                "SELECT id,name FROM categories WHERE is_active=TRUE ORDER BY name"
            )
            course_options = cur.fetchall()
            if errors:
                values = _values_from_module_form(request.form)
                values["course_id"] = course_id_raw
                values["sort_order"] = sort_order_raw
                return render_template(
                    "admin_module_form.html",
                    values=values,
                    errors=errors,
                    module_id=module_id,
                    course_options=course_options,
                    active_page="courses",
                    security_notice=_security_notice(),
                ), 400
            content = admin_content.module_content(module_id, data)
            cur.execute(
                """UPDATE awareness_modules SET title=%s,category=%s,summary=%s,
                content_json=%s::jsonb,is_active=%s,course_id=%s,sort_order=%s WHERE id=%s""",
                (
                    data["title"],
                    data["category"],
                    data["summary"],
                    json.dumps(content),
                    data["is_active"],
                    course_id,
                    sort_order,
                    module_id,
                ),
            )
        flash(f"Module {module_id} saved.", "success")
        return redirect(url_for("admin.course_detail", course_id=course_id))
    except Exception:
        current_app.logger.exception("Module could not be updated.")
        return render_template("error.html"), 503


@admin_bp.post("/modules/<int:module_id>/toggle")
@admin_required
def module_toggle(module_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE awareness_modules SET is_active = NOT is_active WHERE id=%s RETURNING is_active",
                (module_id,),
            )
            row = cur.fetchone()
        if row is None:
            flash(f"Module {module_id} was not found.", "error")
        else:
            flash(
                f"Module {module_id} is now {'active' if row['is_active'] else 'inactive'}.",
                "success",
            )
        return redirect(url_for("admin.modules"))
    except Exception:
        current_app.logger.exception("Module state could not change.")
        return render_template("error.html"), 503


def _blank_module_values():
    return {
        "title": "",
        "category": "",
        "course_id": "",
        "sort_order": "",
        "summary": "",
        "what_is_it": "",
        "why_it_matters": "",
        "warning_signs": "",
        "safe_practices": "",
        "what_to_do": "",
        "is_active": True,
    }


def _module_values(row):
    content = row["content_json"]
    if isinstance(content, str):
        content = json.loads(content)
    content = content or {}
    return {
        "title": row["title"],
        "category": row["category"],
        "course_id": row.get("course_id", ""),
        "sort_order": row.get("sort_order", 0),
        "summary": row["summary"],
        "what_is_it": content.get("what_is_it", ""),
        "why_it_matters": content.get("why_it_matters", ""),
        "warning_signs": "\n".join(content.get("warning_signs") or []),
        "safe_practices": "\n".join(content.get("safe_practices") or []),
        "what_to_do": content.get("what_to_do", ""),
        "is_active": bool(row["is_active"]),
    }


def _values_from_module_form(form):
    return {
        "title": form.get("title", ""),
        "category": form.get("category", ""),
        "course_id": form.get("course_id", ""),
        "sort_order": form.get("sort_order", 0),
        "summary": form.get("summary", ""),
        "what_is_it": form.get("what_is_it", ""),
        "why_it_matters": form.get("why_it_matters", ""),
        "warning_signs": form.get("warning_signs", ""),
        "safe_practices": form.get("safe_practices", ""),
        "what_to_do": form.get("what_to_do", ""),
        "is_active": form.get("is_active") == "1",
    }


# Quiz settings
@admin_bp.route("/settings", methods=["GET", "POST"])
@admin_required
def quiz_settings():
    errors = []
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            if request.method == "POST":
                if not _valid_csrf_token():
                    return _csrf_rejected()
                raw = request.form.get("questions_per_quiz", "")
                number = settings.coerce_int(raw)
                if number is None or not (
                    settings.MIN_QUESTIONS_PER_QUIZ
                    <= number
                    <= settings.MAX_QUESTIONS_PER_QUIZ
                ):
                    errors.append(
                        "Questions per quiz must be a whole number between "
                        f"{settings.MIN_QUESTIONS_PER_QUIZ} and {settings.MAX_QUESTIONS_PER_QUIZ}."
                    )
                if not errors:
                    stored = settings.save_questions_per_quiz(cur, number)
                    flash(
                        f"Quiz settings saved. Each quiz now shows up to {stored} questions.",
                        "success",
                    )
                    return redirect(url_for("admin.quiz_settings"))
            question_limit = settings.questions_per_quiz(cur)
            cur.execute(
                "SELECT COUNT(*)::int AS n FROM categories WHERE is_active=TRUE"
            )
            active_categories = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*)::int AS n FROM questions WHERE is_active=TRUE")
            active_questions = cur.fetchone()["n"]
        return render_template(
            "admin_settings.html",
            question_limit=question_limit,
            active_categories=active_categories,
            active_questions=active_questions,
            errors=errors,
            minimum=settings.MIN_QUESTIONS_PER_QUIZ,
            maximum=settings.MAX_QUESTIONS_PER_QUIZ,
            active_page="settings",
            security_notice=_security_notice(),
        ), 400 if errors else 200
    except Exception:
        current_app.logger.exception("Quiz settings could not load.")
        return render_template("error.html"), 503


# Content import and export
def _render_content_page(errors=None, status=200, summary=None):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*)::int AS n FROM questions")
            total = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*)::int AS n FROM questions WHERE is_active=TRUE")
            active = cur.fetchone()["n"]
        return render_template(
            "admin_content.html",
            errors=errors or [],
            summary=summary,
            question_total=total,
            question_active=active,
            max_questions=admin_content.MAX_IMPORT_QUESTIONS,
            max_bytes=admin_content.MAX_IMPORT_BYTES,
            active_page="content",
            security_notice=_security_notice(),
        ), status
    except Exception:
        current_app.logger.exception("Import/export page could not load.")
        return render_template("error.html"), 503


@admin_bp.get("/content")
@admin_required
def content():
    return _render_content_page()


@admin_bp.get("/content/export")
@admin_required
def content_export():
    # Active questions by default, matching what the public quiz uses; ?all=1 adds the
    # disabled ones for backup purposes.
    include_inactive = request.args.get("all") == "1"
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT q.id, COALESCE(c.name, 'Uncategorized') AS category, q.question_text,
                q.options, q.correct_option, q.explanation, q.question_type, q.scenario_context
                FROM questions q LEFT JOIN categories c ON c.id = q.category_id
                {where} ORDER BY category, q.id""".format(
                    where="" if include_inactive else "WHERE q.is_active = TRUE"
                )
            )
            rows = cur.fetchall()
        body = (
            json.dumps(admin_content.export_payload(rows), indent=2, ensure_ascii=False)
            + "\n"
        )
        return Response(
            body,
            mimetype="application/json",
            headers={
                "Content-Disposition": 'attachment; filename="quiz_questions.json"'
            },
        )
    except Exception:
        current_app.logger.exception("Question export failed.")
        return render_template("error.html"), 503


def _read_import_text():
    """Return (text, error_response) for a file upload or a pasted document."""
    text = request.form.get("content_text", "")
    upload = request.files.get("content_file")
    if upload is not None and upload.filename:
        raw = upload.read(admin_content.MAX_IMPORT_BYTES + 1)
        if len(raw) > admin_content.MAX_IMPORT_BYTES:
            return None, _render_content_page(
                errors=[
                    f"That file is larger than {admin_content.MAX_IMPORT_BYTES // 1024} KB."
                ],
                status=400,
            )
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            return None, _render_content_page(
                errors=["The uploaded file must be UTF-8 encoded JSON."], status=400
            )
    return text, None


def _import_diff(cursor, records):
    """Describe what applying these records would change, without writing anything."""
    categories_new = 0
    checked = set()
    for record in records:
        key = record["category"].lower()
        if key in checked:
            continue
        checked.add(key)
        cursor.execute(
            """SELECT id FROM categories
            WHERE lower(name) = lower(%s) OR slug = %s ORDER BY id LIMIT 1""",
            (record["category"], admin_content.slugify(record["category"])),
        )
        if cursor.fetchone() is None:
            categories_new += 1

    new = 0
    updated = 0
    for record in records:
        target = None
        if record["id"] is not None:
            cursor.execute("SELECT id FROM questions WHERE id=%s", (record["id"],))
            target = cursor.fetchone()
        if target is None:
            cursor.execute(
                """SELECT id FROM questions WHERE lower(question_text)=lower(%s)
                ORDER BY id LIMIT 1""",
                (record["question_text"],),
            )
            target = cursor.fetchone()
        if target is None:
            new += 1
        else:
            updated += 1
    return {
        "new": new,
        "updated": updated,
        "categories_new": categories_new,
        "total": len(records),
    }


@admin_bp.post("/content/import")
@admin_required
def content_import():
    """Step one: validate the document and show exactly what it would change."""
    if not _valid_csrf_token():
        return _csrf_rejected()
    text, error_response = _read_import_text()
    if error_response is not None:
        return error_response
    records, errors = admin_content.parse_import_payload(text)
    if errors:
        return _render_content_page(errors=errors[:25], status=400)
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            diff = _import_diff(cur, records)
        return render_template(
            "admin_import_preview.html",
            diff=diff,
            content_text=text,
            record_count=len(records),
            active_page="content",
            security_notice=_security_notice(),
        )
    except Exception:
        current_app.logger.exception("Import preview failed.")
        return render_template("error.html"), 503


@admin_bp.post("/content/import/apply")
@admin_required
def content_import_apply():
    """Step two: apply a previewed import, after an automatic backup."""
    if not _valid_csrf_token():
        return _csrf_rejected()
    if request.form.get("confirm") != "apply":
        flash("Tick the confirmation box before applying the import.", "error")
        return redirect(url_for("admin.content"))

    text, error_response = _read_import_text()
    if error_response is not None:
        return error_response
    records, errors = admin_content.parse_import_payload(text)
    if errors:
        return _render_content_page(errors=errors[:25], status=400)

    created = 0
    updated = 0
    new_categories = 0
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            backup_id, _, _ = backup.create_backup(
                cur,
                reason="pre_import",
                label=f"Automatic backup before importing {len(records)} questions",
            )
            category_ids = {}
            for record in records:
                key = record["category"].lower()
                if key in category_ids:
                    continue
                cur.execute(
                    """SELECT id FROM categories
                    WHERE lower(name) = lower(%s) OR slug = %s ORDER BY id LIMIT 1""",
                    (record["category"], admin_content.slugify(record["category"])),
                )
                row = cur.fetchone()
                if row is not None:
                    category_ids[key] = row["id"]
                else:
                    cur.execute(
                        """INSERT INTO categories (name, slug, description, is_active)
                        VALUES (%s, %s, %s, TRUE) RETURNING id""",
                        (
                            record["category"],
                            admin_content.slugify(record["category"]),
                            f"Cybersecurity awareness: {record['category']}.",
                        ),
                    )
                    category_ids[key] = cur.fetchone()["id"]
                    new_categories += 1

            for record in records:
                category_id = category_ids[record["category"].lower()]
                target = None
                if record["id"] is not None:
                    cur.execute("SELECT id FROM questions WHERE id=%s", (record["id"],))
                    target = cur.fetchone()
                if target is None:
                    cur.execute(
                        """SELECT id FROM questions
                        WHERE category_id=%s AND lower(question_text)=lower(%s)
                        ORDER BY id LIMIT 1""",
                        (category_id, record["question_text"]),
                    )
                    target = cur.fetchone()
                values = (
                    category_id,
                    record["question_text"],
                    json.dumps(record["options"]),
                    record["correct_option"],
                    record["correct_options"],
                    record["explanation"],
                    record["question_type"],
                    record["scenario_context"],
                )
                meta = (record["difficulty"], record["points"], record["topic"])
                if target is not None:
                    cur.execute(
                        """UPDATE questions SET category_id=%s, question_text=%s,
                        options=%s::jsonb, correct_option=%s, correct_options=%s, explanation=%s,
                        question_type=%s, scenario_context=%s, difficulty=%s, points=%s, topic=%s
                        WHERE id=%s""",
                        (*values, *meta, target["id"]),
                    )
                    _save_tags(cur, target["id"], record["tags"])
                    updated += 1
                else:
                    cur.execute(
                        """INSERT INTO questions (category_id, question_text, options,
                        correct_option, correct_options, explanation, question_type,
                        scenario_context, is_active, difficulty, points, topic)
                        VALUES (%s, %s, %s::jsonb, %s, %s, %s, %s, %s, TRUE, %s, %s, %s)
                        RETURNING id""",
                        (*values, *meta),
                    )
                    _save_tags(cur, cur.fetchone()["id"], record["tags"])
                    created += 1
        summary = {
            "created": created,
            "updated": updated,
            "new_categories": new_categories,
            "total": len(records),
        }
        flash(
            f"Import applied: {created} new question(s), {updated} updated, "
            f"{new_categories} new categor{'y' if new_categories == 1 else 'ies'}. "
            f"Automatic backup #{backup_id} was taken first.",
            "success",
        )
        return _render_content_page(summary=summary)
    except Exception:
        current_app.logger.exception("Question import failed.")
        return render_template("error.html"), 503


@admin_bp.get("/courses/<int:course_id>")
@admin_required
def course_detail(course_id):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id,name,slug,description,is_active FROM categories WHERE id=%s",
                (course_id,),
            )
            course = cur.fetchone()
            if course is None:
                return "Course not found", 404
            cur.execute(
                """SELECT id,title,summary,is_active,sort_order
                FROM awareness_modules WHERE course_id=%s ORDER BY sort_order,id""",
                (course_id,),
            )
            lessons = cur.fetchall()
            cur.execute(
                """SELECT id,title,slug,status,difficulty,passing_score,sort_order,
                (SELECT COUNT(*)::int FROM quiz_questions qq WHERE qq.quiz_id=z.id) AS question_count
                FROM quizzes z WHERE category_id=%s ORDER BY sort_order,id""",
                (course_id,),
            )
            course_quizzes = cur.fetchall()
        return render_template(
            "admin_course_detail.html",
            course=course,
            lessons=lessons,
            quizzes=course_quizzes,
            active_page="courses",
            security_notice=_security_notice(),
        )
    except Exception:
        current_app.logger.exception("Course editor could not load.")
        return render_template("error.html"), 503
