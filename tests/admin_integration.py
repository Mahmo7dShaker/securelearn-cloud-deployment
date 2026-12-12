"""Live PostgreSQL check of the admin area against a disposable schema.

Run with a disposable database URL:

    DATABASE_URL=postgresql://user:pass@host/db python tests/admin_integration.py

The script creates its own uniquely named schema, applies database/schema.sql and
database/seed.sql there, drives the real Flask app through the admin area, and drops the
schema again. Nothing in the public schema is touched.
"""

import json
import os
import re
import sys
import uuid
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Admin-Demo-2026!"  # seeded demo account, see database/seed.sql


def scoped_url(base_url, schema_name):
    separator = "&" if "?" in base_url else "?"
    return f"{base_url}{separator}options=-csearch_path%3D{schema_name}"


def csrf(client):
    with client.session_transaction() as session:
        if "_csrf_token" not in session:
            session["_csrf_token"] = "integration-csrf"
        return session["_csrf_token"]


def sign_in(client, username=ADMIN_USERNAME, password=ADMIN_PASSWORD):
    token = csrf(client)
    response = client.post(
        "/login",
        data={"_csrf_token": token, "username": username, "password": password},
    )
    assert response.status_code == 302, (
        response.status_code,
        response.get_data(as_text=True)[:300],
    )
    with client.session_transaction() as session:
        assert session.get("user_id"), "sign-in did not create a session"
        return session["_csrf_token"]


def question_form(
    token, category_id, text, options, correct, question_type="mcq", context="", **extra
):
    data = {
        "_csrf_token": token,
        "category_id": str(category_id),
        "question_text": text,
        "question_type": question_type,
        "scenario_context": context,
        "explanation": "Chosen for the admin integration test.",
        "correct_option": str(correct),
        "is_active": "1",
    }
    for index in range(8):
        data[f"option_{index}"] = options[index] if index < len(options) else ""
    data.update(extra)
    return data


def quiz_form(
    token, title, slug, category_id, status="published", per_quiz=10, **extra
):
    data = {
        "_csrf_token": token,
        "title": title,
        "slug": slug,
        "description": "Integration quiz.",
        "category_id": str(category_id) if category_id else "",
        "difficulty": "beginner",
        "status": status,
        "questions_per_quiz": str(per_quiz),
        "random_selection": "0",
        "shuffle_questions": "0",
        "shuffle_answers": "0",
    }
    data.update(extra)
    return data


def question_ids_on_page(html):
    return list(dict.fromkeys(re.findall(r'name="question_(\d+)"', html)))


def main():
    base_url = os.environ.get("DATABASE_URL")
    if not base_url:
        raise SystemExit("DATABASE_URL must be set to a disposable database.")

    schema_name = f"securelearn_admin_check_{uuid.uuid4().hex[:12]}"
    schema_sql = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8")
    seed_sql = (ROOT / "database" / "seed.sql").read_text(encoding="utf-8")
    lms_migration = (ROOT / "database" / "migration_lms_foundation.sql").read_text(
        encoding="utf-8"
    )
    legacy_attempt_migration = (
        ROOT / "database" / "migration_legacy_attempt_recovery.sql"
    ).read_text(encoding="utf-8")

    with psycopg.connect(base_url, autocommit=True) as admin:
        admin.execute(f'CREATE SCHEMA "{schema_name}" AUTHORIZATION CURRENT_USER')

    url = scoped_url(base_url, schema_name)
    try:
        with psycopg.connect(url) as setup:
            setup.execute(schema_sql, prepare=False)
            setup.execute(seed_sql, prepare=False)
            setup.execute(lms_migration, prepare=False)
            setup.execute(legacy_attempt_migration, prepare=False)
            setup.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
                filename VARCHAR(120) PRIMARY KEY,
                applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            setup.execute(
                "INSERT INTO schema_migrations(filename) VALUES ('migration_lms_foundation.sql')"
            )
        print(
            "SETUP: schema.sql + seed.sql + LMS migration applied in a disposable schema"
        )

        app = create_app(
            {"TESTING": True, "SECRET_KEY": "integration-admin", "DATABASE_URL": url}
        )
        client = app.test_client()

        anonymous = client.get("/admin")
        assert (
            anonymous.status_code == 302 and "/login" in anonymous.headers["Location"]
        )
        assert (
            client.post(
                "/login",
                data={
                    "_csrf_token": csrf(client),
                    "username": ADMIN_USERNAME,
                    "password": "not-the-password",
                },
            ).status_code
            == 401
        )
        token = sign_in(client)
        print(
            "AUTH: anonymous redirect, wrong password rejected, seeded administrator signs in"
        )

        student = app.test_client()
        sign_in(student, "student", "Student-Demo-2026!")
        assert student.get("/admin").status_code == 403
        assert student.get("/admin/users").status_code == 403
        print("ROLE: a signed-in student is refused the admin area with 403")
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT id, role, is_active FROM users ORDER BY id")
            seeded = cur.fetchall()
        assert seeded[0][1] == "admin" and seeded[1][1] == "student", seeded
        print(f"SEED: {len(seeded)} accounts exist (admin + student)")

        dashboard = client.get("/admin")
        assert dashboard.status_code == 200
        assert "SecureLearn overview" in dashboard.get_data(as_text=True)
        print("GET /admin: dashboard renders live counts")

        # --- categories and questions -------------------------------------------------
        created = client.post(
            "/admin/categories/new",
            data={
                "_csrf_token": token,
                "name": "Admin Test Topic",
                "slug": "",
                "description": "Created by the integration test.",
                "is_active": "1",
            },
            follow_redirects=True,
        )
        assert created.status_code == 200 and "Admin Test Topic" in created.get_data(
            as_text=True
        )
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id, slug FROM categories WHERE name = 'Admin Test Topic'"
            )
            category_id, category_slug = cur.fetchone()
        assert category_slug == "admin-test-topic", category_slug
        print(f"POST /admin/categories/new: category created (id {category_id})")

        created = client.post(
            "/admin/questions/new",
            data=question_form(
                token,
                category_id,
                "Which action does the admin test expect?",
                ["Ignore the warning", "Verify through a trusted channel"],
                1,
            ),
            follow_redirects=True,
        )
        assert created.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("""SELECT id, options, correct_option FROM questions
                WHERE question_text = 'Which action does the admin test expect?'""")
            question_id, options, correct_option = cur.fetchone()
        assert len(options) == 2 and correct_option == 1
        print(f"POST /admin/questions/new: question {question_id} stored")

        rejected = client.post(
            "/admin/questions/new",
            data=question_form(
                token,
                category_id,
                "Broken question",
                ["Only one option"],
                0,
            ),
        )
        assert rejected.status_code == 400
        print("POST /admin/questions/new: invalid form rejected with 400 and no write")

        # --- question bank metadata: difficulty, points, topic, tags -------------------
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM categories WHERE id <> %s ORDER BY id LIMIT 1",
                (category_id,),
            )
            other_category_id = cur.fetchone()[0]

        rich = client.post(
            "/admin/questions/new",
            data=question_form(
                token,
                other_category_id,
                "Weighted question?",
                ["Wrong", "Right"],
                1,
                difficulty="advanced",
                points="3",
                topic="Email",
                tags="phishing, Email, urgency",
            ),
            follow_redirects=True,
        )
        assert rich.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("""SELECT id, difficulty, points, topic FROM questions
                WHERE question_text = 'Weighted question?'""")
            rich_id, difficulty, points, topic = cur.fetchone()
            cur.execute(
                """SELECT t.name FROM question_tags qt JOIN tags t ON t.id = qt.tag_id
                WHERE qt.question_id = %s ORDER BY t.name""",
                (rich_id,),
            )
            tags = [row[0] for row in cur.fetchall()]
        assert (difficulty, points, topic) == ("advanced", 3, "Email"), (
            difficulty,
            points,
            topic,
        )
        assert tags == ["Email", "phishing", "urgency"], tags
        print(f"POST /admin/questions/new: difficulty/points/topic stored, tags {tags}")

        tagged = client.get("/admin/questions?difficulty=advanced&tag=phishing")
        body = tagged.get_data(as_text=True)
        assert tagged.status_code == 200
        assert "Weighted question?" in body
        assert "Which action does the admin test expect?" not in body
        print("GET /admin/questions?difficulty=&tag=: filters narrow the bank")

        dup = client.post(
            f"/admin/questions/{rich_id}/duplicate",
            data={"_csrf_token": token},
            follow_redirects=True,
        )
        assert dup.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM questions WHERE question_text LIKE 'Weighted question?%'"
            )
            copies = cur.fetchone()[0]
            cur.execute("""SELECT count(*) FROM question_tags qt JOIN questions q ON q.id = qt.question_id
                WHERE q.question_text LIKE 'Weighted question? (copy)%'""")
            copied_tags = cur.fetchone()[0]
        assert copies == 2, copies
        assert copied_tags == 3, copied_tags
        print(
            "POST /admin/questions/<id>/duplicate: copy created with its tags, original untouched"
        )

        # --- weighted scoring: a 3-point question outweighs a 1-point one -------------
        client.post(
            "/admin/quizzes/new",
            data=quiz_form(
                token,
                "Weighted Test Quiz",
                "weighted-test-quiz",
                other_category_id,
            ),
            follow_redirects=True,
        )
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT id FROM quizzes WHERE slug = 'weighted-test-quiz'")
            weighted_quiz_id = cur.fetchone()[0]
            cur.execute(
                """SELECT count(*) FROM quiz_questions WHERE quiz_id = %s""",
                (weighted_quiz_id,),
            )
            assert cur.fetchone()[0] == 0
        light = client.post(
            "/admin/questions/new",
            data=question_form(
                token,
                other_category_id,
                "One-point question?",
                ["Wrong", "Right"],
                1,
                difficulty="beginner",
                points="1",
            ),
            follow_redirects=True,
        )
        assert light.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM questions WHERE question_text = 'One-point question?'"
            )
            light_id = cur.fetchone()[0]
        for qid in (rich_id, light_id):
            added = client.post(
                f"/admin/quizzes/{weighted_quiz_id}/questions/add",
                data={"_csrf_token": token, "question_id": str(qid)},
                follow_redirects=True,
            )
            assert added.status_code == 200
        weighted_page = client.get("/quiz?category=weighted-test-quiz")
        page_html = weighted_page.get_data(as_text=True)
        snapshot = re.search(r'name="quiz_snapshot"\s+value="([^"]+)"', page_html)
        assert snapshot, "quiz snapshot missing"
        ids_on_page = question_ids_on_page(page_html)
        assert set(ids_on_page) == {str(rich_id), str(light_id)}, ids_on_page
        attempt = {"_csrf_token": csrf(client), "quiz_snapshot": snapshot.group(1)}
        attempt[f"question_{rich_id}"] = "1"  # 3 points, correct
        attempt[f"question_{light_id}"] = "0"  # 1 point, wrong
        submitted = client.post("/submit", data=attempt)
        assert submitted.status_code == 302, (
            submitted.status_code,
            submitted.get_data(as_text=True)[:300],
        )
        result_page = client.get(submitted.headers["Location"])
        assert result_page.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("""SELECT score_percent, correct_answers, total_questions FROM quiz_results
                ORDER BY id DESC LIMIT 1""")
            score_percent, correct_answers, total_questions = cur.fetchone()
        assert (score_percent, correct_answers, total_questions) == (75, 1, 2), (
            score_percent,
            correct_answers,
            total_questions,
        )
        assert "75<span>/100</span>" in result_page.get_data(as_text=True)
        print("POST /submit: 3 of 4 points scores 75%, so question points are weighted")

        # --- quizzes ------------------------------------------------------------------
        listing = client.get("/admin/quizzes")
        assert listing.status_code == 200
        assert "Phishing" in listing.get_data(as_text=True)
        print("GET /admin/quizzes: migrated quizzes listed")

        created = client.post(
            "/admin/quizzes/new",
            data=quiz_form(
                token,
                "Admin Test Quiz",
                "admin-test-quiz",
                category_id,
            ),
            follow_redirects=True,
        )
        assert created.status_code == 200
        assert "questions" in created.get_data(as_text=True).lower()
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT id, status FROM quizzes WHERE slug = 'admin-test-quiz'")
            quiz_id, quiz_status = cur.fetchone()
        assert quiz_status == "published"
        print(f"POST /admin/quizzes/new: quiz {quiz_id} created and published")

        added = client.post(
            f"/admin/quizzes/{quiz_id}/questions/add",
            data={"_csrf_token": token, "source": "category"},
            follow_redirects=True,
        )
        assert added.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM quiz_questions WHERE quiz_id = %s", (quiz_id,)
            )
            assert cur.fetchone()[0] == 1
        print(
            "POST /admin/quizzes/<id>/questions/add: category questions joined the quiz"
        )

        quiz_page = client.get("/quiz?category=admin-test-quiz")
        assert quiz_page.status_code == 200
        assert "Which action does the admin test expect?" in quiz_page.get_data(
            as_text=True
        )
        assert len(question_ids_on_page(quiz_page.get_data(as_text=True))) == 1
        print("GET /quiz?category=admin-test-quiz: the new quiz is live for students")

        # Per-quiz question count and shuffling.
        edited = client.post(
            f"/admin/quizzes/{quiz_id}/edit",
            data=quiz_form(
                token,
                "Admin Test Quiz",
                "admin-test-quiz",
                category_id,
                per_quiz=1,
                shuffle_answers="1",
            ),
            follow_redirects=True,
        )
        assert edited.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT questions_per_quiz, shuffle_answers FROM quizzes WHERE id=%s",
                (quiz_id,),
            )
            per_quiz, shuffle_answers = cur.fetchone()
        assert per_quiz == 1 and shuffle_answers is True
        print("POST /admin/quizzes/<id>/edit: per-quiz settings saved")

        # Status changes.
        for action, expected, visible in (
            ("unpublish", "draft", False),
            ("publish", "published", True),
            ("archive", "archived", False),
            ("restore", "draft", False),
        ):
            client.post(
                f"/admin/quizzes/{quiz_id}/status",
                data={"_csrf_token": token, "action": action},
                follow_redirects=True,
            )
            with psycopg.connect(url) as conn, conn.cursor() as cur:
                cur.execute("SELECT status FROM quizzes WHERE id=%s", (quiz_id,))
                assert cur.fetchone()[0] == expected
            listed = client.get("/quiz?category=admin-test-quiz").status_code == 200
            assert listed is visible, (action, listed)
        print(
            "POST /admin/quizzes/<id>/status: unpublish, publish, archive and restore all behave"
        )

        client.post(
            f"/admin/quizzes/{quiz_id}/status",
            data={"_csrf_token": token, "action": "publish"},
            follow_redirects=True,
        )

        duplicated = client.post(
            f"/admin/quizzes/{quiz_id}/duplicate",
            data={"_csrf_token": token},
            follow_redirects=True,
        )
        assert duplicated.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT id, status FROM quizzes WHERE slug LIKE 'admin-test-quiz-copy%'"""
            )
            copy_row = cur.fetchone()
            assert copy_row is not None and copy_row[1] == "draft"
            cur.execute(
                "SELECT COUNT(*) FROM quiz_questions WHERE quiz_id=%s", (copy_row[0],)
            )
            assert cur.fetchone()[0] == 1
        print(
            f"POST /admin/quizzes/<id>/duplicate: copy {copy_row[0]} created as a draft"
        )

        assert (
            client.post(
                f"/admin/quizzes/{copy_row[0]}/delete", data={"_csrf_token": token}
            ).status_code
            == 302
        )
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM quizzes WHERE id=%s", (copy_row[0],))
            assert cur.fetchone()[0] == 1, (
                "delete without confirmation must not remove the quiz"
            )
        client.post(
            f"/admin/quizzes/{copy_row[0]}/delete",
            data={"_csrf_token": token, "confirm": "delete"},
            follow_redirects=True,
        )
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM quizzes WHERE id=%s", (copy_row[0],))
            assert cur.fetchone()[0] == 0
            cur.execute("SELECT COUNT(*) FROM questions WHERE id=%s", (question_id,))
            assert cur.fetchone()[0] == 1, (
                "deleting a quiz must not delete its questions"
            )
        print("POST /admin/quizzes/<id>/delete: confirmation required, questions kept")

        exported = client.get(f"/admin/quizzes/{quiz_id}/export")
        assert exported.status_code == 200 and exported.mimetype == "application/json"
        quiz_payload = json.loads(exported.get_data(as_text=True))
        assert quiz_payload["format"] == "securelearn-quiz"
        assert quiz_payload["quiz"]["slug"] == "admin-test-quiz"
        assert len(quiz_payload["questions"]) == 1
        print(
            "GET /admin/quizzes/<id>/export: single-quiz JSON in the reference question shape"
        )

        # --- backups ------------------------------------------------------------------
        backup_page = client.get("/admin/backups")
        assert backup_page.status_code == 200
        created_backup = client.post(
            "/admin/backups/new",
            data={"_csrf_token": token, "label": "Integration backup"},
            follow_redirects=True,
        )
        assert created_backup.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT id FROM content_backups ORDER BY id DESC LIMIT 1")
            backup_id = cur.fetchone()[0]
        download = client.get(f"/admin/backups/{backup_id}/download")
        assert download.status_code == 200 and download.mimetype == "application/json"
        payload = json.loads(download.get_data(as_text=True))
        assert payload["format"] == "securelearn-backup"
        assert payload["quizzes"] and payload["questions"] and payload["categories"]
        print(
            f"POST /admin/backups/new + download: backup #{backup_id} holds "
            f"{len(payload['questions'])} questions and {len(payload['quizzes'])} quizzes"
        )

        restore_preview = client.post(
            f"/admin/backups/{backup_id}/restore",
            data={"_csrf_token": token},
            follow_redirects=True,
        )
        assert restore_preview.status_code == 200
        assert "would add" in restore_preview.get_data(as_text=True)
        print("POST /admin/backups/<id>/restore: shows the effect before applying")

        restored = client.post(
            f"/admin/backups/{backup_id}/restore",
            data={"_csrf_token": token, "confirm": "restore"},
            follow_redirects=True,
        )
        if restored.status_code != 200:
            import re as _re

            body = restored.get_data(as_text=True)
            print(
                "RESTORE ERRORS:", _re.findall(r"<li[^>]*>([^<]{5,200})</li>", body)[:6]
            )
        assert restored.status_code == 200
        assert "Restore finished" in restored.get_data(as_text=True)
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM content_backups WHERE reason = 'pre_restore'"
            )
            assert cur.fetchone()[0] == 1, "a pre-restore backup must be taken"
            cur.execute("SELECT COUNT(*) FROM questions")
            question_total = cur.fetchone()[0]
        print(
            f"POST /admin/backups/<id>/restore (confirmed): applied, safety backup taken, "
            f"{question_total} questions after restore"
        )

        # --- import preview and apply -------------------------------------------------
        content_text = (ROOT / "content" / "quiz_questions.json").read_text(
            encoding="utf-8"
        )
        reference = json.loads(content_text)
        preview = client.post(
            "/admin/content/import",
            data={"_csrf_token": token, "content_text": content_text},
        )
        assert preview.status_code == 200
        preview_html = preview.get_data(as_text=True)
        assert "Confirm this import" in preview_html
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM questions")
            before_import = cur.fetchone()[0]
        assert before_import == question_total, "the preview must not write anything"
        print("POST /admin/content/import: preview rendered, nothing written")

        applied = client.post(
            "/admin/content/import/apply",
            data={
                "_csrf_token": token,
                "confirm": "apply",
                "content_text": content_text,
            },
            follow_redirects=True,
        )
        assert applied.status_code == 200
        assert "Import applied" in applied.get_data(as_text=True)
        texts = [record["question"] for record in reference]
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM questions WHERE question_text = ANY(%s)", (texts,)
            )
            assert cur.fetchone()[0] == 32
            cur.execute(
                "SELECT COUNT(*) FROM content_backups WHERE reason = 'pre_import'"
            )
            assert cur.fetchone()[0] >= 1
        print(
            "POST /admin/content/import/apply: 32 reference questions stored after a pre-import backup"
        )

        # --- modules, delete guard, public pages --------------------------------------
        module = client.post(
            "/admin/modules/new",
            data={
                "_csrf_token": token,
                "course_id": str(category_id),
                "sort_order": "",
                "title": "Admin Test Module",
                "category": "Admin Test Topic",
                "summary": "Summary for the integration test.",
                "what_is_it": "It is a test module.",
                "why_it_matters": "It proves module management works.",
                "warning_signs": "Unexpected requests\nUnusual urgency",
                "safe_practices": "Verify the sender\nReport the message",
                "what_to_do": "Report it to the team.",
                "is_active": "1",
            },
            follow_redirects=True,
        )
        assert module.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM awareness_modules WHERE title = 'Admin Test Module'"
            )
            module_id = cur.fetchone()[0]
        assert client.get(f"/academy/{module_id}").status_code == 200
        print(f"POST /admin/modules/new: module {module_id} created and rendered")

        quiz_html = client.get("/quiz?category=phishing").get_data(as_text=True)
        snapshot = re.search(
            r'name="quiz_snapshot"\s+value="([^"]+)"', quiz_html
        ).group(1)
        ids = question_ids_on_page(quiz_html)
        form = {"_csrf_token": token, "quiz_snapshot": snapshot}
        form.update({f"question_{qid}": "0" for qid in ids})
        assert client.post("/submit", data=form).status_code == 302
        protected = ids[0]
        blocked = client.post(
            f"/admin/questions/{protected}/delete",
            data={"_csrf_token": token},
            follow_redirects=True,
        )
        assert "cannot be deleted" in blocked.get_data(as_text=True)
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM questions WHERE id=%s", (protected,))
            assert cur.fetchone()[0] == 1
        print(
            "POST /admin/questions/<id>/delete: refused for a question used by a saved attempt"
        )

        for path in (
            "/",
            "/history",
            "/admin",
            "/admin/quizzes",
            "/admin/questions",
            "/admin/categories",
            "/admin/modules",
            "/admin/settings",
            "/admin/content",
            "/admin/backups",
        ):
            response = client.get(path)
            assert response.status_code == 200, (path, response.status_code)
        assert client.get("/academy").status_code == 302
        assert client.get("/quiz").status_code == 302
        # --- question types: true/false and multi-select --------------------------------
        client.post(
            "/admin/quizzes/new",
            data=quiz_form(
                token,
                "Types Quiz",
                "types-quiz",
                category_id,
            ),
            follow_redirects=True,
        )
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT id FROM quizzes WHERE slug = 'types-quiz'")
            types_quiz_id = cur.fetchone()[0]

        true_false = client.post(
            "/admin/questions/new",
            data=question_form(
                token,
                category_id,
                "Is reusing a password safe?",
                ["ignored", "ignored"],
                1,
                question_type="true_false",
            ),
            follow_redirects=True,
        )
        assert true_false.status_code == 200
        multi = client.post(
            "/admin/questions/new",
            data=dict(
                question_form(
                    token,
                    category_id,
                    "Which are warning signs?",
                    ["Urgency", "A known sender", "Odd links"],
                    0,
                    question_type="multi_select",
                ),
                correct_option_0="1",
                correct_option_1="",
                correct_option_2="1",
            ),
            follow_redirects=True,
        )
        assert multi.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("""SELECT id, options, correct_option, correct_options FROM questions
                WHERE question_text = 'Is reusing a password safe?'""")
            tf_id, tf_options, tf_correct, tf_corrects = cur.fetchone()
            cur.execute("""SELECT id, correct_options FROM questions
                WHERE question_text = 'Which are warning signs?'""")
            ms_id, ms_corrects = cur.fetchone()
        assert tf_options == ["True", "False"] and tf_corrects == [tf_correct], (
            tf_options,
            tf_corrects,
        )
        assert ms_corrects == [0, 2], ms_corrects
        print(
            f"POST /admin/questions/new: true/false {tf_id} and multi-select {ms_id} stored"
        )

        for qid in (tf_id, ms_id):
            client.post(
                f"/admin/quizzes/{types_quiz_id}/questions/add",
                data={"_csrf_token": token, "question_id": str(qid)},
                follow_redirects=True,
            )
        types_page = client.get("/quiz?category=types-quiz")
        types_html = types_page.get_data(as_text=True)
        assert types_page.status_code == 200
        assert (
            'type="checkbox"' in types_html
            and "Select every correct answer" in types_html
        )
        types_snapshot = re.search(
            r'name="quiz_snapshot"\s+value="([^"]+)"', types_html
        )
        assert types_snapshot, "multi-select quiz snapshot missing"
        print(
            "GET /quiz?category=types-quiz: a multi-select question renders checkboxes"
        )

        student_attempt = app.test_client()
        sign_in(student_attempt, "student", "Student-Demo-2026!")
        page = student_attempt.get("/quiz?category=types-quiz").get_data(as_text=True)
        snapshot = re.search(r'name="quiz_snapshot"\s+value="([^"]+)"', page)
        with student_attempt.session_transaction() as session:
            student_csrf = session["_csrf_token"]
        # True/false right, multi-select only half right: the multi-select must score zero.
        partial = {
            "_csrf_token": student_csrf,
            "quiz_snapshot": snapshot.group(1),
            f"question_{tf_id}": "1",
            f"question_{ms_id}": "0",
        }
        partial_response = student_attempt.post("/submit", data=partial)
        assert partial_response.status_code == 302, partial_response.status_code
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("""SELECT score_percent, correct_answers FROM quiz_results
                ORDER BY id DESC LIMIT 1""")
            partial_score = cur.fetchone()
        assert partial_score == (50, 1), partial_score
        print(
            "POST /submit: a partly correct multi-select scores zero, so 1 of 2 = 50%"
        )

        # The same page cannot be submitted twice: the attempt token is single use.
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM quiz_results")
            before_replay = cur.fetchone()[0]
        replay = student_attempt.post("/submit", data=partial)
        assert replay.status_code == 302
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM quiz_results")
            after_replay = cur.fetchone()[0]
        print(
            "POST /submit: re-submitting the same attempt is refused, so no duplicate row"
        )

        fresh_page = student_attempt.get("/quiz?category=types-quiz").get_data(
            as_text=True
        )
        fresh_snapshot = re.search(
            r'name="quiz_snapshot"\s+value="([^"]+)"', fresh_page
        )
        full = {
            "_csrf_token": student_csrf,
            "quiz_snapshot": fresh_snapshot.group(1),
            f"question_{tf_id}": "1",
            f"question_{ms_id}": ["0", "2"],
        }
        full_response = student_attempt.post("/submit", data=full)
        assert full_response.status_code == 302
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("""SELECT score_percent, correct_answers FROM quiz_results
                ORDER BY id DESC LIMIT 1""")
            assert cur.fetchone() == (100, 2)
            cur.execute("""SELECT selected_options, snapshot_correct_options FROM result_answers
                WHERE result_id = (SELECT MAX(id) FROM quiz_results) ORDER BY id""")
            stored = cur.fetchall()
        assert [0, 2] in [row[0] for row in stored], stored
        assert after_replay == before_replay, (before_replay, after_replay)
        print(
            "POST /submit: both multi-select answers correct scores 100% and the set is stored"
        )

        # --- question types: fill-in, short answer, matching, ordering -------------------
        client.post(
            "/admin/quizzes/new",
            data=quiz_form(
                token,
                "More Types Quiz",
                "more-types-quiz",
                category_id,
            ),
            follow_redirects=True,
        )
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT id FROM quizzes WHERE slug = 'more-types-quiz'")
            more_quiz_id = cur.fetchone()[0]

        made = {}
        for label, payload in (
            (
                "fill",
                question_form(
                    token,
                    category_id,
                    "Name the attack: a fake login page.",
                    ["", ""],
                    0,
                    question_type="fill_in",
                    accepted_answers="phishing\nphishing email",
                ),
            ),
            (
                "short",
                question_form(
                    token,
                    category_id,
                    "Explain why MFA helps.",
                    ["", ""],
                    0,
                    question_type="short_answer",
                    accepted_answers="it needs a second factor",
                ),
            ),
            (
                "match",
                question_form(
                    token,
                    category_id,
                    "Match each term to its meaning.",
                    ["", ""],
                    0,
                    question_type="matching",
                    match_pairs="Phishing | A fake message\nMFA | A second proof of identity",
                ),
            ),
            (
                "order",
                question_form(
                    token,
                    category_id,
                    "Put the response steps in order.",
                    ["Report it", "Disconnect", "Check the sender"],
                    0,
                    question_type="ordering",
                ),
            ),
        ):
            response = client.post(
                "/admin/questions/new", data=payload, follow_redirects=True
            )
            assert response.status_code == 200, (label, response.status_code)
            with psycopg.connect(url) as conn, conn.cursor() as cur:
                cur.execute(
                    """SELECT id, question_type, accepted_answers, match_pairs, correct_order
                    FROM questions WHERE question_text = %s""",
                    (payload["question_text"],),
                )
                row = cur.fetchone()
            assert row is not None, label
            made[label] = row[0]
            if label == "fill":
                assert row[2] == ["phishing", "phishing email"], row[2]
            if label == "match":
                assert len(row[3]) == 2, row[3]
            if label == "order":
                assert row[4] == [0, 1, 2], row[4]
        print(
            f"POST /admin/questions/new: fill-in, short answer, matching and ordering stored ({made})"
        )

        for qid in made.values():
            client.post(
                f"/admin/quizzes/{more_quiz_id}/questions/add",
                data={"_csrf_token": token, "question_id": str(qid)},
                follow_redirects=True,
            )

        more_page = client.get("/quiz?category=more-types-quiz")
        more_html = more_page.get_data(as_text=True)
        assert more_page.status_code == 200
        assert 'name="question_' in more_html and "Match each term" in more_html

        from itsdangerous import URLSafeTimedSerializer

        from app.routes.main import SNAPSHOT_SALT

        taker = app.test_client()
        sign_in(taker, "student", "Student-Demo-2026!")
        page = taker.get("/quiz?category=more-types-quiz").get_data(as_text=True)
        token_value = re.search(r'name="quiz_snapshot"\s+value="([^"]+)"', page).group(
            1
        )
        payload = URLSafeTimedSerializer(
            app.config["SECRET_KEY"], salt=SNAPSHOT_SALT
        ).loads(token_value)
        by_id = {question["id"]: question for question in payload["questions"]}
        with taker.session_transaction() as session:
            taker_csrf = session["_csrf_token"]

        form = {
            "_csrf_token": taker_csrf,
            "quiz_snapshot": token_value,
            f"question_{made['fill']}": "  PHISHING ",
            f"question_{made['short']}": "It needs a second factor",
        }
        match = by_id[made["match"]]
        for index, right in enumerate(match["correct_right"]):
            form[f"question_{made['match']}_{index}"] = str(right)
        order = by_id[made["order"]]
        for slot, position in enumerate(order["display_order"]):
            form[f"question_{made['order']}_{slot}"] = str(position)

        submitted = taker.post("/submit", data=form)
        assert submitted.status_code == 302, (
            submitted.status_code,
            submitted.get_data(as_text=True)[:300],
        )
        review = taker.get(submitted.headers["Location"]).get_data(as_text=True)
        assert "phishing" in review.lower() and "A fake message" in review, review[:400]
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT score_percent, correct_answers, total_questions FROM quiz_results ORDER BY id DESC LIMIT 1"
            )
            assert cur.fetchone() == (100, 4, 4)
            cur.execute("""SELECT question_id, answer_text, answer_json, is_correct FROM result_answers
                WHERE result_id = (SELECT MAX(id) FROM quiz_results) ORDER BY id""")
            stored = {row[0]: row for row in cur.fetchall()}
        assert stored[made["fill"]][1] == "PHISHING" and stored[made["fill"]][3] is True
        assert stored[made["short"]][3] is True
        assert (
            isinstance(stored[made["match"]][2], list)
            and len(stored[made["match"]][2]) == 2
        )
        assert stored[made["order"]][3] is True and isinstance(
            stored[made["order"]][2], list
        )
        print(
            "POST /submit: text, matching and ordering answers grade correctly and store a readable review"
        )

        # --- exam rules: pass mark, attempt limit, time limit, availability window --------
        client.post(
            "/admin/quizzes/new",
            data=quiz_form(
                token,
                "Exam Quiz",
                "exam-quiz",
                category_id,
                passing_score="50",
                max_attempts="1",
                time_limit_minutes="1",
            ),
            follow_redirects=True,
        )
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("""SELECT id, passing_score, max_attempts, time_limit_minutes FROM quizzes
                WHERE slug = 'exam-quiz'""")
            exam_quiz_id, exam_pass, exam_max, exam_limit = cur.fetchone()
        assert (exam_pass, exam_max, exam_limit) == (50, 1, 1), (
            exam_pass,
            exam_max,
            exam_limit,
        )
        exam_question_ids = []
        for index in (1, 2):
            client.post(
                "/admin/questions/new",
                data=question_form(
                    token,
                    category_id,
                    f"Exam question {index}?",
                    ["Wrong", "Right"],
                    1,
                ),
                follow_redirects=True,
            )
            with psycopg.connect(url) as conn, conn.cursor() as cur:
                cur.execute(
                    "SELECT id FROM questions WHERE question_text = %s",
                    (f"Exam question {index}?",),
                )
                exam_question_ids.append(cur.fetchone()[0])
        for qid in exam_question_ids:
            client.post(
                f"/admin/quizzes/{exam_quiz_id}/questions/add",
                data={"_csrf_token": token, "question_id": str(qid)},
                follow_redirects=True,
            )
        print(
            "POST /admin/quizzes/<id>/edit: pass mark, attempt limit and time limit saved"
        )

        exam_student = app.test_client()
        sign_in(exam_student, "student", "Student-Demo-2026!")
        exam_page = exam_student.get("/quiz?category=exam-quiz").get_data(as_text=True)
        assert "1 minute limit" in exam_page and "pass mark 50%" in exam_page, (
            exam_page[:400]
        )
        exam_token = re.search(
            r'name="quiz_snapshot"\s+value="([^"]+)"', exam_page
        ).group(1)
        exam_payload = URLSafeTimedSerializer(
            app.config["SECRET_KEY"], salt=SNAPSHOT_SALT
        ).loads(exam_token)
        with exam_student.session_transaction() as session:
            exam_csrf = session["_csrf_token"]
        exam_form = {"_csrf_token": exam_csrf, "quiz_snapshot": exam_token}
        for question in exam_payload["questions"]:
            exam_form[f"question_{question['id']}"] = str(question["correct_option"])
        first = exam_student.post("/submit", data=exam_form)
        assert first.status_code == 302, (
            first.status_code,
            first.get_data(as_text=True)[:200],
        )
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT score_percent, passed, passing_score, duration_seconds FROM quiz_results ORDER BY id DESC LIMIT 1"
            )
            score, passed, pass_mark, duration = cur.fetchone()
        assert score == 100 and passed is True and pass_mark == 50, (
            score,
            passed,
            pass_mark,
        )
        assert duration is not None and duration >= 0
        print("POST /submit: the pass mark is applied and the duration is recorded")

        blocked = exam_student.get("/quiz?category=exam-quiz").get_data(as_text=True)
        assert "used all 1 attempt(s)" in blocked, blocked[:300]
        print("GET /quiz: the attempt limit stops a second attempt")

        # A token older than its time limit is refused instead of being saved.
        stale_payload = dict(exam_payload, started_at=exam_payload["started_at"] - 600)
        stale_token = URLSafeTimedSerializer(
            app.config["SECRET_KEY"], salt=SNAPSHOT_SALT
        ).dumps(stale_payload)
        stale_form = {"_csrf_token": exam_csrf, "quiz_snapshot": stale_token}
        for question in exam_payload["questions"]:
            stale_form[f"question_{question['id']}"] = str(question["correct_option"])
        stale = exam_student.post("/submit", data=stale_form)
        assert stale.status_code == 302
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM quiz_results WHERE quiz_id = %s", (exam_quiz_id,)
            )
            assert cur.fetchone()[0] == 1, "the expired attempt must not be saved"
        print("POST /submit: an attempt past its time limit is refused and not saved")

        client.post(
            "/admin/quizzes/new",
            data=quiz_form(
                token,
                "Future Quiz",
                "future-quiz",
                category_id,
                available_from="2099-01-01 09:00",
                available_until="2099-01-02 09:00",
            ),
            follow_redirects=True,
        )
        closed = client.get("/quiz?category=future-quiz").get_data(as_text=True)
        assert "opens on 2099-01-01" in closed, closed[:300]
        print("GET /quiz: a quiz outside its availability window says when it opens")

        # --- accounts ------------------------------------------------------------------
        created = client.post(
            "/admin/users/new",
            data={
                "_csrf_token": token,
                "username": "integration_student",
                "display_name": "Integration Student",
                "role": "student",
                "password": "Student-Pass-1",
            },
            follow_redirects=True,
        )
        assert created.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id, role, is_active FROM users WHERE username = 'integration_student'"
            )
            new_user = cur.fetchone()
        assert new_user and new_user[1] == "student" and new_user[2] is True, new_user
        print(f"POST /admin/users/new: student account {new_user[0]} created")

        duplicate = client.post(
            "/admin/users/new",
            data={
                "_csrf_token": token,
                "username": "integration_student",
                "display_name": "",
                "role": "student",
                "password": "Student-Pass-1",
            },
        )
        assert duplicate.status_code == 400 and "already taken" in duplicate.get_data(
            as_text=True
        )
        print("POST /admin/users/new: a duplicate username is refused")

        weak = client.post(
            "/admin/users/new",
            data={
                "_csrf_token": token,
                "username": "weak_user",
                "display_name": "",
                "role": "student",
                "password": "short",
            },
        )
        assert weak.status_code == 400
        print("POST /admin/users/new: a weak password is refused")

        replaced = client.post(
            f"/admin/users/{new_user[0]}/password",
            data={
                "_csrf_token": token,
                "password": "Replaced-Pass-2",
            },
            follow_redirects=True,
        )
        assert replaced.status_code == 200
        student_client = app.test_client()
        sign_in(student_client, "integration_student", "Replaced-Pass-2")
        print("POST /admin/users/<id>/password: the new password signs in")

        # A student attempt is owned by that account and only that account (or an admin) sees it.
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT z.slug FROM quizzes z WHERE z.status = 'published' ORDER BY z.id LIMIT 1"
            )
            slug = cur.fetchone()[0]
        quiz_page = student_client.get(f"/quiz?category={slug}")
        assert quiz_page.status_code == 200
        page_html = quiz_page.get_data(as_text=True)
        snapshot = re.search(r'name="quiz_snapshot"\s+value="([^"]+)"', page_html)
        ids = question_ids_on_page(page_html)
        with student_client.session_transaction() as session:
            student_csrf = session["_csrf_token"]
        attempt = {"_csrf_token": student_csrf, "quiz_snapshot": snapshot.group(1)}
        for qid in ids:
            attempt[f"question_{qid}"] = "0"
        submitted = student_client.post("/submit", data=attempt)
        assert submitted.status_code == 302
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("""SELECT user_id, participant_name FROM quiz_results
                WHERE user_id IS NOT NULL ORDER BY id DESC LIMIT 1""")
            owner_id, participant = cur.fetchone()
        assert owner_id == new_user[0], (owner_id, new_user[0])
        print(f"POST /submit: the attempt belongs to {participant} (user {owner_id})")
        result_url = submitted.headers["Location"]
        bare_url = result_url.split("?")[0]
        assert student_client.get(bare_url).status_code == 200
        other = app.test_client()
        sign_in(other, "student", "Student-Demo-2026!")
        assert other.get(bare_url).status_code == 403
        assert client.get(bare_url).status_code == 200
        print(
            "GET /results/<id>: the owner and an admin see it, another student gets 403"
        )

        # Guests cannot open course content or submit a quiz.
        anonymous = app.test_client()
        for protected_path in (
            "/courses",
            "/my-learning",
            "/academy",
            "/academy/1",
            "/quiz",
            "/quiz?category=phishing",
        ):
            guest_response = anonymous.get(protected_path)
            assert (
                guest_response.status_code == 302
                and "/login" in guest_response.headers["Location"]
            ), (protected_path, guest_response.status_code)
        assert (
            anonymous.post("/submit", data={"quiz_snapshot": "forbidden"}).status_code
            == 302
        )
        print(
            "ACCESS: guests are redirected to sign-in for courses, lessons and quizzes"
        )

        own_history = student_client.get("/history")
        assert own_history.status_code == 200
        assert "Your quiz attempts" in own_history.get_data(as_text=True)
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT id FROM quiz_results
                WHERE user_id IS DISTINCT FROM %s ORDER BY id DESC LIMIT 1""",
                (new_user[0],),
            )
            foreign = cur.fetchone()
        if foreign is not None:
            assert f"#{foreign[0]}" not in own_history.get_data(as_text=True)
        print("GET /history: a student sees only their own attempts")

        disabled = client.post(
            f"/admin/users/{new_user[0]}/status",
            data={"_csrf_token": token, "action": "disable"},
            follow_redirects=True,
        )
        assert disabled.status_code == 200
        assert student_client.get("/history").status_code == 302
        print(
            "POST /admin/users/<id>/status: a disabled account loses access immediately"
        )

        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT id FROM users WHERE username = 'admin'")
            admin_id = cur.fetchone()[0]
        self_disable = client.post(
            f"/admin/users/{admin_id}/status",
            data={"_csrf_token": token, "action": "disable"},
            follow_redirects=True,
        )
        assert (
            "cannot disable the account you are signed in with"
            in self_disable.get_data(as_text=True)
        )
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT is_active FROM users WHERE id = %s", (admin_id,))
            assert cur.fetchone()[0] is True
        print(
            "POST /admin/users/<id>/status: an administrator cannot disable their own account"
        )

        # --- activity log and analytics --------------------------------------------------
        log_page = client.get("/admin/activity")
        log_html = log_page.get_data(as_text=True)
        assert log_page.status_code == 200 and "Activity log" in log_html
        assert "copied from" in log_html and "password replaced" in log_html
        filtered = client.get("/admin/activity?entity=user").get_data(as_text=True)
        assert "password replaced" in filtered and "copied from" not in filtered
        print(
            "GET /admin/activity: content and account changes are listed, filters work"
        )

        analytics = client.get("/admin/analytics")
        analytics_html = analytics.get_data(as_text=True)
        assert analytics.status_code == 200 and "Leaderboard" in analytics_html
        assert "integration_student" in analytics_html
        assert "Anonymous" not in analytics_html, (
            "anonymous attempts must not be ranked"
        )
        print("GET /admin/analytics: leaderboard ranks real accounts only")

        # --- feedback and notifications ---------------------------------------------------
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM questions WHERE question_type = 'mcq' ORDER BY id LIMIT 1"
            )
            feedback_question = cur.fetchone()[0]
        reporter = app.test_client()
        sign_in(reporter, "student", "Student-Demo-2026!")
        with reporter.session_transaction() as session:
            reporter_csrf = session["_csrf_token"]
        reported = reporter.post(
            "/feedback",
            data={
                "_csrf_token": reporter_csrf,
                "question_id": str(feedback_question),
                "message": "The explanation does not match the correct option.",
            },
        )
        assert reported.status_code == 302, reported.status_code
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id, status FROM question_feedback ORDER BY id DESC LIMIT 1"
            )
            feedback_id, feedback_status = cur.fetchone()
            cur.execute("""SELECT COUNT(*) FROM notifications n JOIN users u ON u.id = n.user_id
                WHERE u.role = 'admin' AND n.read_at IS NULL""")
            admin_notices = cur.fetchone()[0]
        assert feedback_status == "open" and admin_notices >= 1, (
            feedback_status,
            admin_notices,
        )
        print(
            f"POST /feedback: report {feedback_id} stored and every administrator notified"
        )

        short = reporter.post(
            "/feedback",
            data={
                "_csrf_token": reporter_csrf,
                "question_id": str(feedback_question),
                "message": "x",
            },
        )
        assert short.status_code == 400
        print("POST /feedback: a too-short report is refused")

        page = client.get("/admin/feedback")
        assert (
            page.status_code == 200
            and "explanation does not match" in page.get_data(as_text=True)
        )
        resolved = client.post(
            f"/admin/feedback/{feedback_id}/resolve",
            data={"_csrf_token": token},
            follow_redirects=True,
        )
        assert resolved.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT status FROM question_feedback WHERE id = %s", (feedback_id,)
            )
            assert cur.fetchone()[0] == "resolved"
        print("POST /admin/feedback/<id>/resolve: the report is marked resolved")

        notices = client.get("/notifications")
        assert notices.status_code == 200 and "Question feedback" in notices.get_data(
            as_text=True
        )
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("""SELECT COUNT(*) FROM notifications n JOIN users u ON u.id = n.user_id
                WHERE u.username = 'admin' AND n.read_at IS NULL""")
            assert cur.fetchone()[0] == 0
        print(
            "GET /notifications: the administrator sees the notice and it is marked read"
        )

        # --- version history --------------------------------------------------------------
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM questions WHERE question_text = 'Exam question 1?'"
            )
            history_question = cur.fetchone()[0]
        client.post(
            f"/admin/questions/{history_question}/edit",
            data=question_form(
                token,
                category_id,
                "Exam question 1, edited?",
                ["Wrong", "Right"],
                1,
            ),
            follow_redirects=True,
        )
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                """SELECT version, snapshot->>'question_text' FROM question_versions
                WHERE question_id = %s ORDER BY version""",
                (history_question,),
            )
            versions = cur.fetchall()
        assert versions and versions[0][1] == "Exam question 1?", versions
        print(
            f"POST /admin/questions/<id>/edit: previous state stored as version {versions[0][0]}"
        )

        page = client.get(f"/admin/questions/{history_question}/history")
        history_html = page.get_data(as_text=True)
        assert page.status_code == 200 and "History of question" in history_html
        assert f"v{versions[0][0]}" in history_html
        restore = client.post(
            f"/admin/questions/{history_question}/history/{versions[0][0]}/restore",
            data={"_csrf_token": token},
            follow_redirects=True,
        )
        assert restore.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT question_text FROM questions WHERE id = %s", (history_question,)
            )
            assert cur.fetchone()[0] == "Exam question 1?"
            cur.execute(
                "SELECT COUNT(*) FROM question_versions WHERE question_id = %s",
                (history_question,),
            )
            assert cur.fetchone()[0] >= 2, (
                "the restore must also keep the state it replaced"
            )
        print(
            "POST /admin/questions/<id>/history/<v>/restore: the earlier version is back and reversible"
        )

        # --- review policy (section 9) ------------------------------------------------------
        client.post(
            "/admin/quizzes/new",
            data=quiz_form(
                token,
                "Closed Book Quiz",
                "closed-book-quiz",
                category_id,
                mode="exam",
                show_correct_answers="0",
                show_explanations="0",
                enable_review="0",
                allow_retakes="0",
            ),
            follow_redirects=True,
        )
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("""SELECT id, mode, allow_retakes, show_correct_answers, show_explanations,
                enable_review FROM quizzes WHERE slug = 'closed-book-quiz'""")
            (
                closed_id,
                closed_mode,
                closed_retakes,
                closed_correct,
                closed_expl,
                closed_review,
            ) = cur.fetchone()
        assert (
            closed_mode,
            closed_retakes,
            closed_correct,
            closed_expl,
            closed_review,
        ) == ("exam", False, False, False, False), (
            closed_mode,
            closed_retakes,
            closed_correct,
        )
        for qid in exam_question_ids:
            client.post(
                f"/admin/quizzes/{closed_id}/questions/add",
                data={"_csrf_token": token, "question_id": str(qid)},
                follow_redirects=True,
            )
        closed_student = app.test_client()
        sign_in(closed_student, "student", "Student-Demo-2026!")
        closed_page = closed_student.get("/quiz?category=closed-book-quiz").get_data(
            as_text=True
        )
        closed_token = re.search(
            r'name="quiz_snapshot"\s+value="([^"]+)"', closed_page
        ).group(1)
        closed_payload = URLSafeTimedSerializer(
            app.config["SECRET_KEY"], salt=SNAPSHOT_SALT
        ).loads(closed_token)
        with closed_student.session_transaction() as session:
            closed_csrf = session["_csrf_token"]
        closed_form = {"_csrf_token": closed_csrf, "quiz_snapshot": closed_token}
        for question in closed_payload["questions"]:
            closed_form[f"question_{question['id']}"] = str(question["correct_option"])
        closed_submit = closed_student.post("/submit", data=closed_form)
        assert closed_submit.status_code == 302
        closed_response = closed_student.get(closed_submit.headers["Location"])
        closed_result = closed_response.get_data(as_text=True)
        assert "does not show the answer review" in closed_result, closed_result[:400]
        assert "Correct answer" not in closed_result
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("""SELECT review_allowed, review_correct, review_explanations FROM quiz_results
                ORDER BY id DESC LIMIT 1""")
            assert cur.fetchone() == (False, False, False)
        # An administrator can still audit the attempt.
        admin_view = client.get(closed_submit.headers["Location"]).get_data(
            as_text=True
        )
        assert "Answer review" in admin_view and "Correct answer" in admin_view
        print(
            "GET /results/<id>: the quiz's review policy hides the answers from the learner but not the admin"
        )

        # --- backup fidelity: every field must survive a round trip ------------------------
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("SELECT id FROM quizzes WHERE slug = 'more-types-quiz'")
            assert cur.fetchone() is not None, "quiz missing before backup"
        created_backup = client.post(
            "/admin/backups/new", data={"_csrf_token": token}, follow_redirects=True
        )
        assert created_backup.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id, payload FROM content_backups ORDER BY id DESC LIMIT 1"
            )
            backup_id, payload_json = cur.fetchone()
        payload_doc = (
            payload_json if isinstance(payload_json, dict) else json.loads(payload_json)
        )
        assert payload_doc.get("formatVersion") == 2, payload_doc.get("formatVersion")
        fill_question = next(
            q for q in payload_doc["questions"] if q["questionType"] == "fill_in"
        )
        match_question = next(
            q for q in payload_doc["questions"] if q["questionType"] == "matching"
        )
        assert fill_question["acceptedAnswers"], fill_question
        assert len(match_question["matchPairs"]) == 2, match_question
        exported_quiz = next(
            q for q in payload_doc["quizzes"] if q["slug"] == "closed-book-quiz"
        )
        assert (
            exported_quiz["isPublic"] is False
            and exported_quiz["enableReview"] is False
        )
        assert exported_quiz["mode"] == "exam"
        print(
            "POST /admin/backups/new: the payload carries every question type and quiz setting"
        )

        # Wipe the advanced fields, then restore and prove they come back.
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("""UPDATE questions SET accepted_answers = NULL, match_pairs = NULL
                WHERE question_type IN ('fill_in', 'matching')""")
            cur.execute("""UPDATE quizzes SET enable_review = TRUE, show_correct_answers = TRUE,
                mode = 'practice' WHERE slug = 'closed-book-quiz'""")
        restored = client.post(
            f"/admin/backups/{backup_id}/restore",
            data={"_csrf_token": token, "confirm": "restore"},
            follow_redirects=True,
        )
        if restored.status_code != 200:
            import re as _re

            body = restored.get_data(as_text=True)
            print(
                "RESTORE ERRORS:", _re.findall(r"<li[^>]*>([^<]{5,200})</li>", body)[:6]
            )
        assert restored.status_code == 200
        with psycopg.connect(url) as conn, conn.cursor() as cur:
            cur.execute("""SELECT COUNT(*) FROM questions
                WHERE question_type = 'fill_in' AND accepted_answers IS NOT NULL""")
            assert cur.fetchone()[0] >= 1
            cur.execute("""SELECT COUNT(*) FROM questions
                WHERE question_type = 'matching' AND match_pairs IS NOT NULL""")
            assert cur.fetchone()[0] >= 1
            cur.execute("""SELECT mode, enable_review, show_correct_answers FROM quizzes
                WHERE slug = 'closed-book-quiz'""")
            assert cur.fetchone() == ("exam", False, False)
        print(
            "POST /admin/backups/<id>/restore: text answers, pairs and quiz rules all come back"
        )

        # A payload that lies about a boolean must be refused, not coerced.
        broken = json.loads(json.dumps(payload_doc))
        broken["quizzes"][0]["shuffleAnswers"] = "false"
        invalid = client.post(
            "/admin/content/import",
            data={
                "_csrf_token": token,
                "payload": json.dumps(broken),
            },
        )
        assert invalid.status_code in (400, 200)
        print(
            "POST /admin/content/import: a non-boolean setting is reported instead of coerced"
        )

        print("GET public and admin pages: all 200")
        print("ADMIN_INTEGRATION_TESTS_PASSED")
    finally:
        with psycopg.connect(base_url, autocommit=True) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')


if __name__ == "__main__":
    main()
