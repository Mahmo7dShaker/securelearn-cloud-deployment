"""Learner routes for courses, lessons, quizzes, and results."""

import hmac
import json
import re
import secrets
from datetime import datetime

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app import auth, notifications, quizzes
from app.db import get_db_connection
from app.scoring import calculate_points_score
from app.settings import questions_per_quiz

main_bp = Blueprint("main", __name__)
SNAPSHOT_SALT = "securelearn-quiz-snapshot-v1"
SNAPSHOT_MAX_AGE_SECONDS = 60 * 60 * 4
MAX_QUIZ_QUESTIONS = 10


def _valid_csrf_token():
    supplied = request.form.get("_csrf_token", "")
    expected = session.get("_csrf_token", "")
    return bool(supplied and expected and hmac.compare_digest(supplied, expected))


def _allowed_attempts(context):
    """How many attempts this quiz allows one account, or None for unlimited."""
    if context.get("allow_retakes") is False:
        return 1
    limit = context.get("max_attempts")
    return limit if isinstance(limit, int) and limit > 0 else None


def _review_payload(question, answer):
    """What the review page needs, stored as readable text rather than indexes."""
    if "pairs" in answer:
        return [
            {
                "left": question["match_pairs"][left]["left"],
                "right": question["right_options"][right],
            }
            for left, right in sorted(answer["pairs"].items())
        ]
    if "order" in answer:
        ordered = sorted(answer["order"].items(), key=lambda item: item[1])
        return [
            question["options"][question["display_order"][slot]] for slot, _ in ordered
        ]
    return None


def _normalise_text(value):
    """Compare typed answers ignoring case, padding and repeated spaces."""
    return re.sub(r"\s+", " ", (value or "").strip()).lower()


def _snapshot_serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=SNAPSHOT_SALT)


def _quiz_payload(selected_quiz, questions):
    """The signed quiz token: which quiz this is, its rules, and its questions."""
    return {
        "quiz_id": selected_quiz["id"],
        "quiz_title": selected_quiz["title"],
        "is_public": bool(selected_quiz.get("is_public")),
        "started_at": datetime.now().timestamp(),
        "time_limit_minutes": selected_quiz.get("time_limit_minutes"),
        "passing_score": selected_quiz.get("passing_score"),
        "review_allowed": selected_quiz.get("enable_review", True),
        "review_correct": selected_quiz.get("show_correct_answers", True),
        "review_explanations": selected_quiz.get("show_explanations", True),
        "allow_retakes": selected_quiz.get("allow_retakes", True),
        "max_attempts": selected_quiz.get("max_attempts"),
        # One token per rendered quiz page: the submission is single-use and the result link
        # carries an unguessable token so an anonymous attempt is not enumerable by its id.
        "attempt_nonce": secrets.token_urlsafe(24),
        "access_token": secrets.token_urlsafe(24),
        "questions": questions,
    }


def _unpack_snapshot(payload):
    """Accept the current payload and the older bare question list."""
    if isinstance(payload, dict):
        return payload
    # Tokens signed before accounts existed carry only questions; they stay usable as before.
    return {
        "quiz_id": None,
        "quiz_title": None,
        "is_public": True,
        "questions": payload,
    }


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
        text_question = q.get("question_type") in (
            "fill_in",
            "short_answer",
            "matching",
        )
        if text_question:
            if options != []:
                return False
        elif (
            not isinstance(options, list)
            or not 2 <= len(options) <= 8
            or any(
                not isinstance(option, str) or not option.strip() or len(option) > 500
                for option in options
            )
        ):
            return False
        if text_question:
            if type(correct) is not int:
                return False
        elif type(correct) is not int or not 0 <= correct < len(options):
            return False
        for field, limit in (
            ("question_text", 2000),
            ("explanation", 3000),
            ("category_name", 80),
        ):
            value = q.get(field)
            if not isinstance(value, str) or not value.strip() or len(value) > limit:
                return False
        question_type = q.get("question_type")
        if question_type not in (
            "mcq",
            "scenario",
            "true_false",
            "multi_select",
            "fill_in",
            "short_answer",
            "matching",
            "ordering",
        ):
            return False
        if question_type in ("fill_in", "short_answer"):
            accepted = q.get("accepted_answers")
            if (
                not isinstance(accepted, list)
                or not 1 <= len(accepted) <= 10
                or any(
                    not isinstance(value, str) or not value.strip() or len(value) > 200
                    for value in accepted
                )
            ):
                return False
        if question_type == "matching":
            pairs = q.get("match_pairs")
            rights = q.get("right_options")
            mapping = q.get("correct_right")
            if (
                not isinstance(pairs, list)
                or not 2 <= len(pairs) <= 6
                or any(
                    not isinstance(pair, dict)
                    or not pair.get("left")
                    or not pair.get("right")
                    for pair in pairs
                )
            ):
                return False
            if (
                not isinstance(rights, list)
                or len(rights) != len(pairs)
                or not isinstance(mapping, list)
                or len(mapping) != len(pairs)
                or sorted(mapping) != list(range(len(pairs)))
            ):
                return False
        if question_type == "ordering":
            order = q.get("display_order")
            if not isinstance(order, list) or sorted(order) != list(
                range(len(options))
            ):
                return False
        correct_options = q.get("correct_options", [correct])
        if question_type in ("fill_in", "short_answer", "matching"):
            if correct_options != []:
                return False
        else:
            if (
                not isinstance(correct_options, list)
                or not 1 <= len(correct_options) <= 8
                or any(
                    type(value) is not int or not 0 <= value < len(options)
                    for value in correct_options
                )
                or len(set(correct_options)) != len(correct_options)
            ):
                return False
            if question_type == "multi_select" and len(correct_options) < 2:
                return False
        context = q.get("scenario_context")
        if context is not None and (
            not isinstance(context, str) or len(context) > 2000
        ):
            return False
        if type(q.get("category_id")) is not int or q["category_id"] <= 0:
            return False
        points = q.get("points", 1)
        if type(points) is not int or not 1 <= points <= 100:
            return False
    return True


@main_bp.get("/")
def index():
    """Public landing page with counts that reflect the current course-based LMS."""
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute("""SELECT COUNT(*)::int AS n
                FROM categories c
                WHERE c.is_active=TRUE AND (
                    EXISTS (SELECT 1 FROM awareness_modules m
                            WHERE m.course_id=c.id AND m.is_active=TRUE)
                    OR EXISTS (SELECT 1 FROM quizzes z
                               WHERE z.category_id=c.id AND z.status='published'
                                 AND EXISTS (SELECT 1 FROM quiz_questions qq
                                             JOIN questions q ON q.id=qq.question_id
                                             WHERE qq.quiz_id=z.id AND q.is_active=TRUE))
                )""")
            course_count = cur.fetchone()["n"]
            cur.execute("""SELECT COUNT(*)::int AS n FROM awareness_modules m
                JOIN categories c ON c.id=m.course_id AND c.is_active=TRUE
                WHERE m.is_active=TRUE""")
            lesson_count = cur.fetchone()["n"]
            cur.execute("""SELECT COUNT(*)::int AS n FROM quizzes z
                JOIN categories c ON c.id=z.category_id AND c.is_active=TRUE
                WHERE z.status='published'
                  AND EXISTS (SELECT 1 FROM quiz_questions qq
                              JOIN questions q ON q.id=qq.question_id
                              WHERE qq.quiz_id=z.id AND q.is_active=TRUE)""")
            quiz_count = cur.fetchone()["n"]
        return render_template(
            "index.html",
            course_count=course_count,
            lesson_count=lesson_count,
            quiz_count=quiz_count,
        )
    except Exception:
        current_app.logger.exception("Home page could not load.")
        return render_template("error.html"), 503


@main_bp.get("/academy")
@auth.login_required
def academy():
    """Legacy Academy URL now leads to the unified course catalogue."""
    return redirect(url_for("main.my_learning"))


@main_bp.get("/academy/<int:module_id>")
@auth.login_required
def module_detail(module_id):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            user = auth.current_user()
            cur.execute(
                """SELECT m.id,m.course_id,m.title,m.content_json,c.name AS course_name
                FROM awareness_modules m JOIN categories c ON c.id=m.course_id
                WHERE m.id=%s AND m.is_active=TRUE AND c.is_active=TRUE""",
                (module_id,),
            )
            row = cur.fetchone()
            if row is None:
                return "Learning lesson not found", 404
            cur.execute(
                """SELECT completed_at FROM lesson_progress
                WHERE user_id=%s AND module_id=%s""",
                (user["id"], module_id),
            )
            progress = cur.fetchone()
        content = row["content_json"]
        if isinstance(content, str):
            content = json.loads(content)
        return render_template(
            "module.html", module=content, lesson=row, is_completed=progress is not None
        )
    except Exception:
        current_app.logger.exception("Learning module could not load.")
        return render_template("error.html"), 503


@main_bp.get("/quiz")
@auth.login_required
def quiz():
    """Show the published quiz list first, then the quiz the visitor picked."""
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            published = quizzes.fetch_published_quizzes(cur)
            slug = request.args.get("category", "").strip().lower()
            default_limit = questions_per_quiz(cur)
            if not slug:
                return redirect(url_for("main.my_learning"))
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
                return "Invalid quiz category.", 400
            selected_quiz = quizzes.find_quiz_for_slug(cur, slug)
            if selected_quiz is None:
                return "Quiz not found.", 404
            user = auth.current_user()
            if not selected_quiz.get("is_public") and user is None:
                return redirect(url_for("auth.login", next=request.full_path))
            problem = quizzes.availability_problem(selected_quiz, datetime.now())
            if problem:
                return render_template(
                    "quiz.html",
                    quizzes=published,
                    questions=None,
                    question_limit=default_limit,
                    notice=problem,
                )
            # The same rule the submission enforces: retakes off means one attempt, and the
            # attempt limit applies whether or not retakes are allowed.
            allowed = _allowed_attempts(
                {
                    "allow_retakes": selected_quiz.get("allow_retakes", True),
                    "max_attempts": selected_quiz.get("max_attempts"),
                }
            )
            if user is not None and allowed is not None:
                used = quizzes.attempts_used(cur, selected_quiz["id"], user["id"])
                if used >= allowed:
                    return render_template(
                        "quiz.html",
                        quizzes=published,
                        questions=None,
                        question_limit=default_limit,
                        notice=f"You have used all {allowed} attempt(s) for "
                        f"{selected_quiz['title']}.",
                    )
            rows = quizzes.fetch_quiz_questions(cur, selected_quiz["id"])
        if not rows:
            # A published quiz can still be empty (its questions were retired or rewritten).
            # Show the quiz list with a notice rather than a dead end.
            return render_template(
                "quiz.html",
                quizzes=published,
                questions=None,
                question_limit=default_limit,
                notice=f"{selected_quiz['title']} has no questions available yet.",
            )
        snapshot = quizzes.build_quiz_snapshot(rows, selected_quiz)
        if not _valid_snapshot(snapshot):
            current_app.logger.error("Quiz produced an invalid question snapshot.")
            return render_template("error.html"), 503
        payload = _quiz_payload(selected_quiz, snapshot)
        token = _snapshot_serializer().dumps(payload)
        return render_template(
            "quiz.html",
            quizzes=published,
            questions=snapshot,
            snapshot_token=token,
            selected_quiz=selected_quiz,
            question_limit=selected_quiz["questions_per_quiz"],
        )
    except Exception:
        current_app.logger.exception("Quiz could not load.")
        return render_template("error.html"), 503


@main_bp.post("/submit")
@auth.login_required
def submit():
    if not _valid_csrf_token():
        return "Invalid or expired form token. Refresh the quiz and try again.", 400
    try:
        payload = _snapshot_serializer().loads(
            request.form.get("quiz_snapshot", ""), max_age=SNAPSHOT_MAX_AGE_SECONDS
        )
    except (BadSignature, SignatureExpired, TypeError):
        return "Invalid or expired quiz snapshot. Refresh the quiz and try again.", 400
    context = _unpack_snapshot(payload)
    questions = context.get("questions")
    quiz_id = context.get("quiz_id")
    if not _valid_snapshot(questions):
        return "Invalid quiz snapshot. Refresh the quiz and try again.", 400
    user = auth.current_user()
    if not context.get("is_public") and user is None:
        return redirect(url_for("auth.login", next=url_for("main.quiz")))
    started_at = context.get("started_at")
    limit = context.get("time_limit_minutes")
    if isinstance(limit, int) and limit > 0 and isinstance(started_at, (int, float)):
        elapsed = datetime.now().timestamp() - started_at
        if elapsed > limit * 60 + 30:
            flash(
                "Time ran out before this attempt was submitted, so it was not saved.",
                "error",
            )
            return redirect(url_for("main.quiz"))
    duration = (
        int(datetime.now().timestamp() - started_at)
        if isinstance(started_at, (int, float))
        else None
    )

    expected_fields = {"_csrf_token", "quiz_snapshot"}
    expected_fields.update(
        f"question_{q['id']}"
        for q in questions
        if q["question_type"] not in ("matching", "ordering")
    )
    multi_ids = {
        f"question_{q['id']}" for q in questions if q["question_type"] == "multi_select"
    }
    structured = {}
    for q in questions:
        if q["question_type"] == "matching":
            structured[q["id"]] = [
                f"question_{q['id']}_{index}" for index in range(len(q["match_pairs"]))
            ]
        elif q["question_type"] == "ordering":
            structured[q["id"]] = [
                f"question_{q['id']}_{index}" for index in range(len(q["options"]))
            ]
    expected_fields.update(field for fields in structured.values() for field in fields)
    if set(request.form.keys()) != expected_fields:
        return "Unexpected or missing form fields. Refresh the quiz and try again.", 400
    if any(
        len(request.form.getlist(field)) != 1
        for field in expected_fields
        if field not in multi_ids
    ):
        return (
            "Duplicate form fields are not accepted. Refresh the quiz and try again.",
            400,
        )

    answers = []
    for q in questions:
        question_type = q["question_type"]
        if question_type in ("fill_in", "short_answer"):
            text = (request.form.get(f"question_{q['id']}") or "").strip()
            if not text:
                flash("Answer every question before submitting.", "error")
                return redirect(url_for("main.quiz"))
            if len(text) > 2000:
                return "One or more submitted answers are invalid.", 400
            accepted = {_normalise_text(value) for value in q["accepted_answers"]}
            answers.append((q, {"text": text}, _normalise_text(text) in accepted))
            continue
        if question_type == "matching":
            mapping = {}
            for index, field in enumerate(structured[q["id"]]):
                raw = request.form.get(field, "")
                if not re.fullmatch(r"\d{1,2}", raw):
                    flash("Answer every question before submitting.", "error")
                    return redirect(url_for("main.quiz"))
                mapping[index] = int(raw)
            if any(value >= len(q["right_options"]) for value in mapping.values()):
                return "One or more submitted answers are invalid.", 400
            answers.append(
                (q, {"pairs": mapping}, mapping == dict(enumerate(q["correct_right"])))
            )
            continue
        if question_type == "ordering":
            positions = {}
            for index, field in enumerate(structured[q["id"]]):
                raw = request.form.get(field, "")
                if not re.fullmatch(r"\d{1,2}", raw):
                    flash("Answer every question before submitting.", "error")
                    return redirect(url_for("main.quiz"))
                positions[index] = int(raw)
            if sorted(positions.values()) != list(range(len(q["options"]))):
                return "Each item needs a different position.", 400
            expected = {
                index: q["display_order"][index] for index in range(len(q["options"]))
            }
            answers.append((q, {"order": positions}, positions == expected))
            continue
        raw_values = request.form.getlist(f"question_{q['id']}")
        if not raw_values:
            flash("Answer every question before submitting.", "error")
            return redirect(url_for("main.quiz"))
        if any(not re.fullmatch(r"\d{1,2}", value) for value in raw_values):
            return "One or more submitted answers are invalid.", 400
        selected_options = sorted({int(value) for value in raw_values})
        if any(value >= len(q["options"]) for value in selected_options):
            return "One or more submitted answers are invalid.", 400
        correct_options = set(q.get("correct_options") or [q["correct_option"]])
        answers.append(
            (q, {"options": selected_options}, set(selected_options) == correct_options)
        )

    correct = sum(int(ok) for _, _, ok in answers)

    def selected_for_row(answer):
        return (answer.get("options") or [0])[0]

    total_points = sum(q.get("points", 1) for q in questions)
    earned_points = sum(q.get("points", 1) for q, _, ok in answers if ok)
    score = calculate_points_score(earned_points, total_points)
    try:
        participant = (
            (user["display_name"] or user["username"]) if user else "Anonymous"
        )
        passing_score = context.get("passing_score")
        passed = None if not isinstance(passing_score, int) else score >= passing_score
        # Tokens signed before the attempt lifecycle existed carry no nonce; give them one so
        # every saved attempt still has a single-use identifier.
        attempt_nonce = context.get("attempt_nonce") or secrets.token_urlsafe(24)
        access_token = context.get("access_token") or secrets.token_urlsafe(24)
        allowed = _allowed_attempts(context)
        with get_db_connection() as conn, conn.cursor() as cur:
            if quiz_id is not None:
                cur.execute(
                    """SELECT z.status,c.is_active FROM quizzes z
                    JOIN categories c ON c.id=z.category_id WHERE z.id=%s""",
                    (quiz_id,),
                )
                current_quiz = cur.fetchone()
                if (
                    current_quiz is None
                    or current_quiz["status"] != "published"
                    or not current_quiz["is_active"]
                ):
                    conn.rollback()
                    return "This quiz is no longer available.", 403
            # Serialise one person's submissions so two tabs cannot both pass the attempt limit.
            if user is not None:
                cur.execute(
                    "SELECT id FROM users WHERE id = %s FOR UPDATE", (user["id"],)
                )
            if user is not None and quiz_id is not None and allowed is not None:
                cur.execute(
                    """SELECT COUNT(*)::int AS used FROM quiz_results
                    WHERE quiz_id = %s AND user_id = %s""",
                    (quiz_id, user["id"]),
                )
                if cur.fetchone()["used"] >= allowed:
                    conn.rollback()
                    flash(
                        "You have used all the attempts allowed for this quiz.", "error"
                    )
                    return redirect(url_for("main.quiz"))
            # A signed-in attempt belongs to the account; a public quiz may be taken anonymously.
            cur.execute(
                """INSERT INTO quiz_results
                (participant_name,score,total_questions,correct_answers,score_percent,user_id,quiz_id,
                 passed,passing_score,duration_seconds,review_allowed,review_correct,
                 review_explanations,attempt_token,access_token,status)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'submitted')
                ON CONFLICT (attempt_token) DO NOTHING RETURNING id""",
                (
                    participant[:100],
                    correct,
                    len(answers),
                    correct,
                    score,
                    user["id"] if user else None,
                    quiz_id,
                    passed,
                    passing_score if isinstance(passing_score, int) else None,
                    duration,
                    bool(context.get("review_allowed", True)),
                    bool(context.get("review_correct", True)),
                    bool(context.get("review_explanations", True)),
                    attempt_nonce,
                    access_token,
                ),
            )
            inserted = cur.fetchone()
            if inserted is None:
                conn.rollback()
                flash(
                    "This attempt was already submitted. Open the quiz again to start a new one.",
                    "error",
                )
                return redirect(url_for("main.quiz"))
            result_id = inserted["id"]
            cur.executemany(
                """INSERT INTO result_answers
                (result_id,question_id,selected_option,selected_options,answer_text,answer_json,
                 is_correct,snapshot_question_text,snapshot_options,snapshot_correct_option,
                 snapshot_correct_options,snapshot_accepted_answers,snapshot_match_pairs,
                 snapshot_correct_order,snapshot_explanation,snapshot_question_type,
                 snapshot_scenario_context,snapshot_category_name)
                VALUES(%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s::jsonb,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s)""",
                [
                    (
                        result_id,
                        q["id"],
                        selected_for_row(answer),
                        answer.get("options"),
                        answer.get("text"),
                        json.dumps(_review_payload(q, answer))
                        if _review_payload(q, answer) is not None
                        else None,
                        ok,
                        q["question_text"],
                        json.dumps(q["options"]),
                        q["correct_option"],
                        q.get("correct_options") or [q["correct_option"]],
                        q.get("accepted_answers") or None,
                        json.dumps(q["match_pairs"]) if q.get("match_pairs") else None,
                        q.get("display_order") or q.get("correct_order") or None,
                        q["explanation"],
                        q["question_type"],
                        q["scenario_context"],
                        q["category_name"],
                    )
                    for q, answer, ok in answers
                ],
            )
        return redirect(url_for("main.result", result_id=result_id, t=access_token))
    except Exception:
        current_app.logger.exception("Quiz submission could not be saved.")
        return render_template("error.html"), 503


@main_bp.get("/results/<int:result_id>")
def result(result_id):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT r.id,r.score,r.total_questions,r.correct_answers,r.score_percent,r.submitted_at,
                r.user_id,r.quiz_id,r.passed,r.passing_score,r.duration_seconds,
                r.review_allowed,r.review_correct,r.review_explanations,
                r.legacy_quiz_title,r.legacy_imported,COALESCE(z.title,r.legacy_quiz_title) AS quiz_title
                FROM quiz_results r LEFT JOIN quizzes z ON z.id=r.quiz_id WHERE r.id=%s""",
                (result_id,),
            )
            result_row = cur.fetchone()
            if result_row is None:
                return "Result not found", 404
            user = auth.current_user()
            supplied = request.args.get("t", "")
            owns = user is not None and (
                user["role"] == "admin" or user["id"] == result_row["user_id"]
            )
            cur.execute(
                "SELECT access_token FROM quiz_results WHERE id=%s", (result_id,)
            )
            stored_token = cur.fetchone()["access_token"]
            has_token = bool(
                stored_token
                and supplied
                and hmac.compare_digest(stored_token, supplied)
            )
            if result_row["user_id"] is None:
                # An anonymous attempt is only reachable through its own unguessable link.
                if not (has_token or owns):
                    return "Result not found", 404
            elif not (owns or has_token):
                return render_template("forbidden.html"), 403
            cur.execute(
                """SELECT COALESCE(ra.snapshot_question_text,q.question_text) AS question_text,
                COALESCE(ra.snapshot_options,q.options) AS options,
                COALESCE(ra.snapshot_correct_option,q.correct_option) AS correct_option,
                ra.selected_options, ra.snapshot_correct_options, ra.answer_text, ra.answer_json,
                ra.snapshot_accepted_answers, ra.snapshot_match_pairs, ra.snapshot_correct_order,
                COALESCE(ra.snapshot_explanation,q.explanation) AS explanation,
                COALESCE(ra.snapshot_question_type,q.question_type) AS question_type,
                CASE WHEN ra.snapshot_question_text IS NOT NULL THEN ra.snapshot_scenario_context
                     ELSE q.scenario_context END AS scenario_context,
                COALESCE(ra.snapshot_category_name,c.name) AS category_name,
                ra.question_id, ra.selected_option,ra.is_correct
                FROM result_answers ra LEFT JOIN questions q ON q.id=ra.question_id
                LEFT JOIN categories c ON c.id=q.category_id
                WHERE ra.result_id=%s ORDER BY ra.id""",
                (result_id,),
            )
            answers = cur.fetchall()
        # The policy is the one stored with the attempt, so a later quiz edit cannot rewrite
        # what a learner is allowed to see about an attempt already submitted.
        owner = auth.current_user()
        # Only an administrator can see an answer review the quiz turned off.
        privileged = owner is not None and owner["role"] == "admin"
        review_allowed = result_row["review_allowed"] is not False or privileged
        return render_template(
            "result.html",
            result=result_row,
            answers=answers if review_allowed else [],
            review_allowed=review_allowed,
            review_correct=result_row["review_correct"] is not False,
            review_explanations=result_row["review_explanations"] is not False,
            incorrect_count=result_row["total_questions"]
            - result_row["correct_answers"],
        )
    except Exception:
        current_app.logger.exception("Stored result could not load.")
        return render_template("error.html"), 503


@main_bp.post("/feedback")
def feedback():
    """Report a problem with one question, from the result page."""
    if not _valid_csrf_token():
        return "Invalid or expired form token. Reload the page and try again.", 400
    try:
        question_id = int(request.form.get("question_id", ""))
        attempt_id = request.form.get("attempt_id", "")
        attempt_id = int(attempt_id) if attempt_id.isdigit() else None
    except (TypeError, ValueError):
        return "Choose a question to report.", 400
    message = (request.form.get("message") or "").strip()[:2000]
    if len(message) < 5:
        return "Describe the problem in a few words.", 400
    user = auth.current_user()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT question_text FROM questions WHERE id = %s", (question_id,)
            )
            question = cur.fetchone()
            if question is None:
                return "Question not found", 404
            cur.execute(
                """INSERT INTO question_feedback (question_id, attempt_id, user_id, message)
                VALUES (%s, %s, %s, %s) RETURNING id""",
                (question_id, attempt_id, user["id"] if user else None, message),
            )
            feedback_id = cur.fetchone()["id"]
        notifications.notify_admins(
            f"Question feedback #{feedback_id} on question #{question_id} from "
            f"{user['username'] if user else 'an anonymous visitor'}.",
            url_for("admin.feedback_list"),
        )
        flash("Thank you. Your report is with the administrator.", "success")
        return redirect(
            url_for("main.result", result_id=attempt_id)
            if attempt_id
            else url_for("main.quiz")
        )
    except Exception:
        current_app.logger.exception("Feedback could not be saved.")
        return render_template("error.html"), 503


@main_bp.get("/notifications")
@auth.login_required
def notifications_page():
    user = auth.current_user()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            rows = notifications.for_user(cur, user["id"])
            notifications.mark_all_read(cur, user["id"])
        return render_template("notifications.html", items=rows)
    except Exception:
        current_app.logger.exception("Notifications could not load.")
        return render_template("error.html"), 503


@main_bp.get("/dashboard")
def dashboard():
    # Retain the old URL for bookmarks, but keep the project within the simple-results scope.
    return redirect(url_for("main.history"))


@main_bp.get("/history")
@auth.login_required
def history():
    user = auth.current_user()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            if user["role"] == "admin":
                cur.execute("""SELECT r.id, r.score_percent, r.correct_answers, r.total_questions,
                    r.submitted_at, r.participant_name, COALESCE(z.title,r.legacy_quiz_title) AS quiz_title
                    FROM quiz_results r LEFT JOIN quizzes z ON z.id = r.quiz_id
                    ORDER BY r.submitted_at DESC, r.id DESC LIMIT 100""")
            else:
                cur.execute(
                    """SELECT r.id, r.score_percent, r.correct_answers, r.total_questions,
                    r.submitted_at, r.participant_name, COALESCE(z.title,r.legacy_quiz_title) AS quiz_title
                    FROM quiz_results r LEFT JOIN quizzes z ON z.id = r.quiz_id
                    WHERE r.user_id = %s ORDER BY r.submitted_at DESC, r.id DESC LIMIT 100""",
                    (user["id"],),
                )
            attempts = cur.fetchall()
        return render_template(
            "history.html", attempts=attempts, viewing_all=user["role"] == "admin"
        )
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


# Courses and learner progress
@main_bp.get("/courses")
@auth.login_required
def courses_list():
    return redirect(url_for("main.my_learning"))


@main_bp.get("/my-learning")
@auth.login_required
def my_learning():
    user = auth.current_user()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT c.id,c.name,c.description,
                (SELECT COUNT(*)::int FROM awareness_modules m
                 WHERE m.course_id=c.id AND m.is_active=TRUE) AS lesson_count,
                (SELECT COUNT(*)::int FROM quizzes z
                 WHERE z.category_id=c.id AND z.status='published'
                   AND EXISTS (SELECT 1 FROM quiz_questions qq JOIN questions q ON q.id=qq.question_id
                               WHERE qq.quiz_id=z.id AND q.is_active=TRUE)) AS quiz_count,
                (SELECT COUNT(*)::int FROM awareness_modules m
                 JOIN lesson_progress lp ON lp.module_id=m.id AND lp.user_id=%s
                 WHERE m.course_id=c.id AND m.is_active=TRUE) AS lessons_done,
                (SELECT COUNT(DISTINCT z.id)::int FROM quizzes z
                 JOIN quiz_results r ON r.quiz_id=z.id AND r.user_id=%s AND r.passed IS TRUE
                 WHERE z.category_id=c.id AND z.status='published') AS quizzes_done
                FROM categories c
                WHERE c.is_active=TRUE
                  AND (EXISTS (SELECT 1 FROM awareness_modules m WHERE m.course_id=c.id AND m.is_active=TRUE)
                    OR EXISTS (SELECT 1 FROM quizzes z WHERE z.category_id=c.id AND z.status='published'
                        AND EXISTS (SELECT 1 FROM quiz_questions qq JOIN questions q ON q.id=qq.question_id
                                    WHERE qq.quiz_id=z.id AND q.is_active=TRUE)))
                ORDER BY c.name""",
                (user["id"], user["id"]),
            )
            rows = cur.fetchall()
        courses = []
        for row in rows:
            total = row["lesson_count"] + row["quiz_count"]
            completed = row["lessons_done"] + row["quizzes_done"]
            item = dict(row)
            item["progress"] = round(completed * 100 / total) if total else 0
            item["completed"] = bool(total and completed == total)
            courses.append(item)
        return render_template("my_learning.html", courses=courses)
    except Exception:
        current_app.logger.exception("Student learning dashboard could not load.")
        return render_template("error.html"), 503


@main_bp.get("/courses/<int:course_id>")
@auth.login_required
def course_detail(course_id):
    user = auth.current_user()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id,name,description FROM categories WHERE id=%s AND is_active=TRUE",
                (course_id,),
            )
            course = cur.fetchone()
            if course is None:
                return "Course not found", 404
            cur.execute(
                """SELECT m.id,m.title,m.summary,m.sort_order,
                (lp.completed_at IS NOT NULL) AS completed
                FROM awareness_modules m
                LEFT JOIN lesson_progress lp ON lp.module_id=m.id AND lp.user_id=%s
                WHERE m.course_id=%s AND m.is_active=TRUE
                ORDER BY m.sort_order,m.id""",
                (user["id"], course_id),
            )
            lessons = cur.fetchall()
            cur.execute(
                """SELECT z.id,z.title,z.slug,z.description,z.difficulty,z.mode,
                z.passing_score,z.sort_order,
                (SELECT MAX(r.score_percent) FROM quiz_results r
                 WHERE r.quiz_id=z.id AND r.user_id=%s) AS best_score,
                (SELECT r.score_percent FROM quiz_results r
                 WHERE r.quiz_id=z.id AND r.user_id=%s
                 ORDER BY r.submitted_at DESC,r.id DESC LIMIT 1) AS latest_score,
                EXISTS (SELECT 1 FROM quiz_results r
                        WHERE r.quiz_id=z.id AND r.user_id=%s AND r.passed IS TRUE) AS passed
                FROM quizzes z
                WHERE z.category_id=%s AND z.status='published'
                  AND EXISTS (SELECT 1 FROM quiz_questions qq JOIN questions q ON q.id=qq.question_id
                              WHERE qq.quiz_id=z.id AND q.is_active=TRUE)
                ORDER BY z.sort_order,z.id""",
                (user["id"], user["id"], user["id"], course_id),
            )
            course_quizzes = cur.fetchall()
        total = len(lessons) + len(course_quizzes)
        completed = sum(1 for row in lessons if row["completed"]) + sum(
            1 for row in course_quizzes if row["passed"]
        )
        progress = round(completed * 100 / total) if total else 0
        return render_template(
            "course_detail.html",
            course=course,
            lessons=lessons,
            quizzes=course_quizzes,
            progress=progress,
            completed=completed,
            total=total,
        )
    except Exception:
        current_app.logger.exception("Course details could not load.")
        return render_template("error.html"), 503


@main_bp.post("/academy/<int:module_id>/complete")
@auth.login_required
def lesson_complete(module_id):
    if not _valid_csrf_token():
        return "Invalid or expired form token. Reload the page and try again.", 400
    user = auth.current_user()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT m.course_id FROM awareness_modules m
                JOIN categories c ON c.id=m.course_id
                WHERE m.id=%s AND m.is_active=TRUE AND c.is_active=TRUE""",
                (module_id,),
            )
            row = cur.fetchone()
            if row is None:
                return "Learning lesson not found", 404
            cur.execute(
                """INSERT INTO lesson_progress (user_id,module_id)
                VALUES (%s,%s) ON CONFLICT (user_id,module_id) DO NOTHING""",
                (user["id"], module_id),
            )
            course_id = row["course_id"]
        flash("Lesson marked as complete.", "success")
        return redirect(url_for("main.course_detail", course_id=course_id))
    except Exception:
        current_app.logger.exception("Lesson completion could not be saved.")
        return render_template("error.html"), 503
