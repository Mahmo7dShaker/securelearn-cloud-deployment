"""Admin-area tests that run without a PostgreSQL server.

Database access is replaced with a scripted cursor stub, so these tests cover
PIN handling, CSRF, validation, every admin write path and template rendering.
Live-database behaviour is covered by tests/admin_integration.py.
"""

import json
import unittest
from pathlib import Path
from typing import ClassVar
from unittest.mock import patch

from app import admin_content, auth, create_app, settings
from app.routes import admin as admin_routes

CONTENT_FILE = Path(__file__).resolve().parents[1] / "content" / "quiz_questions.json"


class ScriptedCursor:
    """Minimal cursor stub: SQL is matched by substring, first match wins."""

    rowcount = 0

    def __init__(self, responses=None):
        self.responses = dict(responses or {})
        self.calls = []
        self._rows = []
        self._one = None

    def execute(self, sql, params=None):
        self.calls.append((sql, params))
        for key, value in self.responses.items():
            if key in sql:
                if isinstance(value, list):
                    self._rows = list(value)
                    self._one = value[0] if value else None
                elif value is None:
                    self._rows = []
                    self._one = None
                else:
                    self._rows = [value]
                    self._one = value
                return
        self._rows = []
        self._one = None

    def executemany(self, sql, params):
        self.calls.append((sql, list(params)))

    def fetchall(self):
        return list(self._rows)

    def fetchone(self):
        return self._one

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def sql_containing(self, needle):
        return [sql for sql, _ in self.calls if needle in sql]


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor
        self.committed = False

    def cursor(self):
        return self._cursor

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class UniqueViolation(Exception):
    """Stands in for psycopg.errors.UniqueViolation in the stub."""


def question_form(**overrides):
    data = {
        "_csrf_token": "csrf",
        "category_id": "2",
        "question_text": "Which action is safest?",
        "question_type": "mcq",
        "scenario_context": "",
        "explanation": "Verify through a trusted channel.",
        "option_0": "Click the link",
        "option_1": "Verify the sender",
        "option_2": "",
        "option_3": "",
        "correct_option": "1",
        "is_active": "1",
    }
    data.update(overrides)
    return data


class AdminTestCase(unittest.TestCase):
    """Admin requests made by a signed-in administrator account."""

    user: ClassVar[dict] = {
        "id": 1,
        "username": "admin",
        "display_name": "Administrator",
        "role": "admin",
        "is_active": True,
        "password_changed_at": None,
    }

    def setUp(self):
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-secret-admin"})
        self.client = self.app.test_client()

    def csrf(self):
        with self.client.session_transaction() as session:
            if "_csrf_token" not in session:
                session["_csrf_token"] = "csrf"
            return session["_csrf_token"]

    def sign_in(self, user=None):
        """Put a signed-in account in the session, as the real sign-in would."""
        with self.client.session_transaction() as session:
            session["user_id"] = (user or self.user)["id"]
            if "_csrf_token" not in session:
                session["_csrf_token"] = "csrf"
            return session["_csrf_token"]

    def sign_out(self):
        with self.client.session_transaction() as session:
            session.pop("user_id", None)

    def _patches(self, responses, user=None):
        admin_cursor = ScriptedCursor(responses)
        user_responses = {"FROM users WHERE id": dict(user or self.user)}
        auth_cursor = ScriptedCursor(user_responses)
        return admin_cursor, [
            patch.object(
                admin_routes,
                "get_db_connection",
                return_value=FakeConnection(admin_cursor),
            ),
            patch.object(
                auth, "get_db_connection", return_value=FakeConnection(auth_cursor)
            ),
        ]

    def get(self, path, responses=None, user=None):
        cursor, patches = self._patches(responses, user)
        for item in patches:
            item.start()
        try:
            response = self.client.get(path)
        finally:
            for item in patches:
                item.stop()
        return response, cursor

    def post(self, path, data, responses=None, user=None):
        cursor, patches = self._patches(responses, user)
        for item in patches:
            item.start()
        try:
            response = self.client.post(path, data=data)
        finally:
            for item in patches:
                item.stop()
        return response, cursor


class AdminAccessTests(AdminTestCase):
    def test_anonymous_visitor_is_sent_to_sign_in(self):
        response, _ = self.get("/admin/questions")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_sign_in_page_renders_a_form_with_csrf(self):
        response, _ = self.get("/login")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('name="_csrf_token"', html)
        self.assertIn('name="username"', html)
        self.assertIn('name="password"', html)
        self.assertIn('type="password"', html)

    def test_a_student_cannot_reach_the_admin_area(self):
        student = {
            "id": 2,
            "username": "student",
            "display_name": "Student",
            "role": "student",
            "is_active": True,
            "password_changed_at": None,
        }
        self.sign_in(student)
        response, _ = self.get("/admin/questions", user=student)
        self.assertEqual(response.status_code, 403)
        self.assertIn("needs an administrator", response.get_data(as_text=True))

    def test_old_pin_address_redirects_to_the_real_sign_in(self):
        response, _ = self.get("/admin/login")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_a_signed_in_administrator_reaches_the_dashboard(self):
        self.sign_in()
        response, _ = self.get("/admin", responses={"FROM quiz_results": None})
        self.assertEqual(response.status_code, 200)

    def test_disabled_account_loses_its_session_on_the_next_request(self):
        disabled = dict(self.user, is_active=False)
        self.sign_in(disabled)
        response, _ = self.get("/admin/questions", user=disabled)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])
        with self.client.session_transaction() as session:
            self.assertIsNone(session.get("user_id"))

    def test_sign_out_clears_the_session(self):
        token = self.sign_in()
        response, _ = self.post("/admin/logout", {"_csrf_token": token})
        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as session:
            self.assertIsNone(session.get("user_id"))

    def test_sign_out_requires_a_form_token(self):
        self.sign_in()
        response, _ = self.post("/admin/logout", {})
        self.assertEqual(response.status_code, 400)

    def test_admin_pages_are_marked_no_store(self):
        response, _ = self.get("/login")
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(response.headers["X-Robots-Tag"], "noindex, nofollow")

    def test_demo_password_warning_is_shown_until_the_password_changes(self):
        self.sign_in()
        response, _ = self.get("/admin", responses={"FROM quiz_results": None})
        self.assertIn("demo password", response.get_data(as_text=True))
        changed = dict(self.user, password_changed_at="2026-12-12 10:00:00")
        response, _ = self.get(
            "/admin", responses={"FROM quiz_results": None}, user=changed
        )
        self.assertNotIn("demo password", response.get_data(as_text=True))


class AdminValidationTests(unittest.TestCase):
    def test_valid_question_form(self):
        data, errors = admin_content.normalize_question_form(question_form(), {2, 3})
        self.assertEqual(errors, [])
        self.assertEqual(data["options"], ["Click the link", "Verify the sender"])
        self.assertEqual(data["correct_option"], 1)
        self.assertTrue(data["is_active"])
        self.assertIsNone(data["scenario_context"])

    def test_trailing_blank_options_are_dropped_but_middle_blanks_are_rejected(self):
        form = question_form(option_1="", option_2="")
        form["option_0"] = "Only one real option"
        _, errors = admin_content.normalize_question_form(form, {2})
        self.assertTrue(any("between 2 and 8" in error for error in errors))

        form = question_form(option_0="A", option_1="", option_2="C", option_3="D")
        _, errors = admin_content.normalize_question_form(form, {2})
        self.assertTrue(any("cannot be left blank" in error for error in errors))

    def test_correct_option_must_be_in_range(self):
        _, errors = admin_content.normalize_question_form(
            question_form(correct_option="5"), {2}
        )
        self.assertTrue(any("correct" in error for error in errors))
        _, errors = admin_content.normalize_question_form(
            question_form(correct_option=""), {2}
        )
        self.assertTrue(any("correct" in error for error in errors))

    def test_unknown_category_is_rejected(self):
        _, errors = admin_content.normalize_question_form(
            question_form(category_id="99"), {2}
        )
        self.assertIn("Choose an existing category.", errors)

    def test_scenario_context_is_optional_but_validated(self):
        # The shipped reference file has scenario questions without a context block.
        data, errors = admin_content.normalize_question_form(
            question_form(question_type="scenario", scenario_context=""), {2}
        )
        self.assertEqual(errors, [])
        self.assertIsNone(data["scenario_context"])
        data, errors = admin_content.normalize_question_form(
            question_form(
                question_type="scenario", scenario_context="You get an invoice."
            ),
            {2},
        )
        self.assertEqual(errors, [])
        self.assertEqual(data["scenario_context"], "You get an invoice.")
        _, errors = admin_content.normalize_question_form(
            question_form(question_type="scenario", scenario_context="x" * 2001), {2}
        )
        self.assertTrue(any("Scenario context" in error for error in errors))

    def test_over_long_question_is_rejected(self):
        _, errors = admin_content.normalize_question_form(
            question_form(question_text="x" * 2001), {2}
        )
        self.assertTrue(any("2000 characters" in error for error in errors))

    def test_category_slug_is_generated_and_validated(self):
        data, errors = admin_content.normalize_category_form(
            {"name": "Incident Reporting"}
        )
        self.assertEqual(errors, [])
        self.assertEqual(data["slug"], "incident-reporting")
        self.assertFalse(data["is_active"])

        _, errors = admin_content.normalize_category_form(
            {"name": "Bad", "slug": "Not A Slug"}
        )
        self.assertTrue(any("Slug must be" in error for error in errors))

        _, errors = admin_content.normalize_category_form({"name": ""})
        self.assertIn("Category name is required.", errors)

    def test_module_lines_are_split_and_counted(self):
        data, errors = admin_content.normalize_module_form(
            {
                "title": "Phishing",
                "category": "Phishing",
                "summary": "Summary",
                "what_is_it": "Text",
                "why_it_matters": "Text",
                "warning_signs": "Urgency\n\nUnknown sender\n",
                "safe_practices": "Verify the sender",
                "what_to_do": "Report it",
            }
        )
        self.assertEqual(errors, [])
        self.assertEqual(data["warning_signs"], ["Urgency", "Unknown sender"])

        _, errors = admin_content.normalize_module_form(
            {
                "title": "T",
                "category": "C",
                "summary": "S",
                "what_is_it": "W",
                "why_it_matters": "Y",
                "warning_signs": "",
                "safe_practices": "S",
                "what_to_do": "D",
            }
        )
        self.assertIn("Warning signs needs at least 1 entry.", errors)

    def test_shipped_content_file_imports_cleanly(self):
        records, errors = admin_content.parse_import_payload(
            CONTENT_FILE.read_text(encoding="utf-8")
        )
        self.assertEqual(errors, [])
        self.assertEqual(len(records), 32)
        self.assertEqual(len({record["category"] for record in records}), 10)
        self.assertTrue(
            all(
                record["question_type"] in admin_content.QUESTION_TYPES
                for record in records
            )
        )

    def test_import_rejects_bad_payloads(self):
        _, errors = admin_content.parse_import_payload("{not json")
        self.assertTrue(errors and "Invalid JSON" in errors[0])

        _, errors = admin_content.parse_import_payload("[]")
        self.assertTrue(errors)

        bad_correct = json.dumps(
            [
                {
                    "category": "Phishing",
                    "question": "Q",
                    "options": ["a", "b"],
                    "correct_index": 7,
                    "explanation": "E",
                    "question_type": "mcq",
                }
            ]
        )
        _, errors = admin_content.parse_import_payload(bad_correct)
        self.assertTrue(any("correct_index" in error for error in errors))

        duplicate = json.dumps(
            [
                {
                    "category": "Phishing",
                    "question": "Same",
                    "options": ["a", "b"],
                    "correct_index": 0,
                    "explanation": "E",
                    "question_type": "mcq",
                }
            ]
            * 2
        )
        _, errors = admin_content.parse_import_payload(duplicate)
        self.assertTrue(
            any("duplicates an earlier question" in error for error in errors)
        )

        bad_context = json.dumps(
            [
                {
                    "category": "Phishing",
                    "question": "Q",
                    "options": ["a", "b"],
                    "correct_index": 0,
                    "explanation": "E",
                    "question_type": "scenario",
                    "scenario_context": 42,
                }
            ]
        )
        _, errors = admin_content.parse_import_payload(bad_context)
        self.assertTrue(any("scenario_context" in error for error in errors))

    def test_export_shape_matches_the_reference_file(self):
        payload = admin_content.export_payload(
            [
                {
                    "id": 4,
                    "category": "Phishing",
                    "question_text": "Q",
                    "options": ["a", "b"],
                    "correct_option": 1,
                    "explanation": "E",
                    "question_type": "mcq",
                    "scenario_context": None,
                }
            ]
        )
        self.assertEqual(
            list(payload[0]),
            [
                "id",
                "category",
                "question",
                "options",
                "correct_index",
                "explanation",
                "question_type",
                "scenario_context",
            ],
        )
        reference = json.loads(CONTENT_FILE.read_text(encoding="utf-8"))[0]
        self.assertEqual(list(reference), list(payload[0]))

    def test_settings_helpers_clamp_to_the_supported_range(self):
        self.assertEqual(settings.clamp_questions_per_quiz(5), 5)
        self.assertEqual(settings.clamp_questions_per_quiz(0), 1)
        self.assertEqual(settings.clamp_questions_per_quiz(99), 10)
        self.assertEqual(
            settings.clamp_questions_per_quiz("abc"),
            settings.DEFAULT_QUESTIONS_PER_QUIZ,
        )
        self.assertEqual(
            settings.clamp_questions_per_quiz(True), settings.DEFAULT_QUESTIONS_PER_QUIZ
        )


class AdminPageRenderTests(AdminTestCase):
    def test_dashboard_renders_counts(self):
        self.sign_in()
        response, _ = self.get(
            "/admin",
            {
                "AS attempts_total": {
                    "questions_total": 44,
                    "questions_active": 32,
                    "categories_total": 14,
                    "categories_active": 12,
                    "modules_total": 15,
                    "modules_active": 15,
                    "attempts_total": 7,
                },
                "FROM app_settings WHERE key": {"value": 10},
            },
        )
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("32 / 44", html)
        self.assertIn("SecureLearn overview", html)
        self.assertIn("Administration", html)

    def test_question_list_renders_rows_and_actions(self):
        self.sign_in()
        response, _ = self.get(
            "/admin/questions",
            {
                "option_count": [
                    {
                        "id": 4,
                        "question_text": "Which action is safest?",
                        "question_type": "scenario",
                        "is_active": True,
                        "correct_option": 1,
                        "option_count": 4,
                        "category_name": "Phishing",
                    }
                ],
                "SELECT id, name FROM categories ORDER BY name": [
                    {"id": 2, "name": "Phishing"}
                ],
            },
        )
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("#4", html)
        self.assertIn("Which action is safest?", html)
        self.assertIn("Scenario", html)
        self.assertIn("/admin/questions/4/edit", html)

    def test_question_form_renders_existing_values(self):
        self.sign_in()
        response, _ = self.get(
            "/admin/questions/4/edit",
            {
                "FROM questions WHERE id=%s": {
                    "id": 4,
                    "category_id": 2,
                    "question_text": "Existing question",
                    "options": ["a", "b", "c"],
                    "correct_option": 2,
                    "explanation": "Because",
                    "question_type": "mcq",
                    "scenario_context": None,
                    "is_active": True,
                    "difficulty": "advanced",
                    "points": 3,
                    "topic": "Email",
                    "correct_options": [2],
                },
                "FROM quiz_questions WHERE question_id": {"n": 2},
                "FROM question_tags qt JOIN tags": [{"name": "phishing"}],
                "SELECT id, name FROM categories ORDER BY name": [
                    {"id": 2, "name": "Phishing"}
                ],
            },
        )
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("Existing question", html)
        self.assertIn("Edit question #4", html)
        self.assertIn('value="2" checked', html)

    def test_category_page_renders_inline_forms(self):
        self.sign_in()
        response, _ = self.get(
            "/admin/categories",
            {
                "FROM categories c LEFT JOIN questions": [
                    {
                        "id": 2,
                        "name": "Phishing",
                        "slug": "phishing",
                        "description": "Desc",
                        "is_active": True,
                        "question_count": 4,
                        "active_question_count": 4,
                    }
                ],
            },
        )
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("Phishing", html)
        self.assertIn("/admin/categories/2/edit", html)
        self.assertIn("4 active of 4 question(s)", html)

    def test_module_pages_render(self):
        self.sign_in()
        listing, _ = self.get(
            "/admin/modules",
            {
                "FROM awareness_modules m": [
                    {
                        "id": 1,
                        "title": "Phishing Awareness",
                        "category": "Phishing",
                        "summary": "Summary",
                        "is_active": True,
                        "sort_order": 0,
                        "course_name": "Phishing",
                    }
                ],
            },
        )
        self.assertEqual(listing.status_code, 200)
        self.assertIn("Phishing Awareness", listing.get_data(as_text=True))

        form, _ = self.get(
            "/admin/modules/1/edit",
            {
                "FROM awareness_modules WHERE id=%s": {
                    "id": 1,
                    "title": "Phishing Awareness",
                    "category": "Phishing",
                    "summary": "Summary",
                    "is_active": True,
                    "content_json": {
                        "what_is_it": "Text",
                        "why_it_matters": "Text",
                        "warning_signs": ["Urgency"],
                        "safe_practices": ["Verify"],
                        "what_to_do": "Report",
                    },
                },
            },
        )
        self.assertEqual(form.status_code, 200)
        self.assertIn("Urgency", form.get_data(as_text=True))

    def test_settings_page_renders_current_value(self):
        self.sign_in()
        response, _ = self.get(
            "/admin/settings",
            {
                "FROM app_settings WHERE key": {"value": 6},
                "AS n FROM categories WHERE is_active": {"n": 12},
                "AS n FROM questions WHERE is_active": {"n": 32},
            },
        )
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('value="6"', html)
        self.assertIn("12 active course(s)", html)

    def test_content_page_renders_import_and_export(self):
        self.sign_in()
        response, _ = self.get(
            "/admin/content",
            {
                "AS n FROM questions WHERE is_active": {"n": 32},
                "AS n FROM questions": {"n": 44},
            },
        )
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("/admin/content/export", html)
        self.assertIn('enctype="multipart/form-data"', html)

    def test_public_pages_still_render(self):
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/history")


class AdminQuestionWriteTests(AdminTestCase):
    def test_create_question_persists_validated_values(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/questions/new",
            question_form(_csrf_token=token),
            {
                "SELECT id, name FROM categories ORDER BY name": [
                    {"id": 2, "name": "Phishing"}
                ],
                "INSERT INTO questions": {"id": 45},
            },
        )
        self.assertEqual(response.status_code, 302)
        insert = next(
            params for sql, params in cursor.calls if "INSERT INTO questions" in sql
        )
        self.assertEqual(insert[0], 2)
        self.assertEqual(insert[1], "Which action is safest?")
        self.assertEqual(json.loads(insert[2]), ["Click the link", "Verify the sender"])
        self.assertEqual(insert[3], 1)

    def test_create_question_rejects_invalid_input_without_writing(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/questions/new",
            question_form(
                _csrf_token=token,
                option_1="",
                correct_option="0",
            ),
            {
                "SELECT id, name FROM categories ORDER BY name": [
                    {"id": 2, "name": "Phishing"}
                ],
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Nothing was saved.", response.get_data(as_text=True))
        self.assertFalse(cursor.sql_containing("INSERT INTO questions"))

    def test_create_question_requires_csrf(self):
        self.sign_in()
        response, cursor = self.post(
            "/admin/questions/new", question_form(_csrf_token="wrong")
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(cursor.calls)

    def test_edit_question_updates_the_row(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/questions/4/edit",
            question_form(_csrf_token=token),
            {
                "FROM questions WHERE id=%s": {
                    "id": 4,
                    "category_id": 2,
                    "question_text": "Old",
                    "options": ["a", "b"],
                    "correct_option": 0,
                    "explanation": "Old",
                    "question_type": "mcq",
                    "scenario_context": None,
                    "is_active": True,
                    "difficulty": "beginner",
                    "points": 1,
                    "topic": None,
                    "correct_options": [0],
                },
                "FROM quiz_questions WHERE question_id": {"n": 0},
                "INSERT INTO tags": {"id": 1},
                "SELECT id, name FROM categories ORDER BY name": [
                    {"id": 2, "name": "Phishing"}
                ],
                "UPDATE questions SET": {"id": 4},
            },
        )
        self.assertEqual(response.status_code, 302)
        update = next(
            params for sql, params in cursor.calls if "UPDATE questions SET" in sql
        )
        self.assertEqual(update[-1], 4)
        self.assertEqual(update[-4:-1], ("beginner", 1, None))

    def test_toggle_flips_the_active_flag(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/questions/4/toggle",
            {"_csrf_token": token},
            {
                "UPDATE questions SET is_active": {"is_active": False},
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(cursor.sql_containing("is_active = NOT is_active"))

    def test_delete_is_refused_for_a_question_used_by_saved_results(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/questions/4/delete",
            {"_csrf_token": token},
            {
                "FROM result_answers WHERE question_id": {"used": 3},
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(cursor.sql_containing("DELETE FROM questions"))
        with self.client.session_transaction() as session:
            flashes = session.get("_flashes") or []
        self.assertTrue(any("cannot be deleted" in message for _, message in flashes))

    def test_delete_removes_an_unused_question(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/questions/4/delete",
            {"_csrf_token": token},
            {
                "FROM result_answers WHERE question_id": {"used": 0},
                "DELETE FROM questions": {"id": 4},
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(cursor.sql_containing("DELETE FROM questions"))


class AdminCategoryWriteTests(AdminTestCase):
    def test_create_category(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/categories/new",
            {
                "_csrf_token": token,
                "name": "Incident Reporting",
                "slug": "",
                "description": "Reporting",
                "is_active": "1",
            },
            {"INSERT INTO categories": {"id": 15}},
        )
        self.assertEqual(response.status_code, 302)
        insert = next(
            params for sql, params in cursor.calls if "INSERT INTO categories" in sql
        )
        self.assertEqual(
            insert[:3], ("Incident Reporting", "incident-reporting", "Reporting")
        )
        self.assertTrue(insert[3])

    def test_duplicate_category_is_reported_without_crashing(self):
        token = self.sign_in()
        cursor = ScriptedCursor({"FROM categories c LEFT JOIN questions": []})
        original = cursor.execute

        def failing_execute(sql, params=None):
            if "INSERT INTO categories" in sql:
                cursor.calls.append((sql, params))
                raise UniqueViolation("duplicate key value violates unique constraint")
            return original(sql, params)

        cursor.execute = failing_execute
        with (
            patch.object(
                admin_routes, "get_db_connection", return_value=FakeConnection(cursor)
            ),
            patch.object(
                auth,
                "get_db_connection",
                return_value=FakeConnection(
                    ScriptedCursor({"FROM users WHERE id": dict(self.user)})
                ),
            ),
        ):
            response = self.client.post(
                "/admin/categories/new",
                data={
                    "_csrf_token": token,
                    "name": "Phishing",
                    "slug": "phishing",
                    "is_active": "1",
                },
            )
        self.assertEqual(response.status_code, 400)
        self.assertIn("already exists", response.get_data(as_text=True))

    def test_update_category_writes_all_fields(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/categories/2/edit",
            {
                "_csrf_token": token,
                "name": "Phishing",
                "slug": "phishing",
                "description": "Updated",
                "is_active": "1",
            },
            {"UPDATE categories SET": {"id": 2}},
        )
        self.assertEqual(response.status_code, 302)
        update = next(
            params for sql, params in cursor.calls if "UPDATE categories SET" in sql
        )
        self.assertEqual(update, ("Phishing", "phishing", "Updated", True, 2))

    def test_toggle_category(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/categories/2/toggle",
            {"_csrf_token": token},
            {
                "UPDATE categories SET is_active": {
                    "is_active": False,
                    "name": "Phishing",
                },
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(cursor.sql_containing("NOT is_active"))


class AdminSettingsWriteTests(AdminTestCase):
    def test_saving_a_valid_limit_upserts_the_setting(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/settings",
            {
                "_csrf_token": token,
                "questions_per_quiz": "5",
            },
            {
                "FROM app_settings WHERE key": {"value": 5},
                "AS n FROM categories WHERE is_active": {"n": 12},
                "AS n FROM questions WHERE is_active": {"n": 32},
            },
        )
        self.assertEqual(response.status_code, 302)
        upsert = next(
            params for sql, params in cursor.calls if "INSERT INTO app_settings" in sql
        )
        self.assertEqual(upsert, (settings.QUESTIONS_PER_QUIZ_KEY, "5"))

    def test_out_of_range_limits_are_rejected(self):
        token = self.sign_in()
        for value in ("0", "11", "abc", ""):
            response, cursor = self.post(
                "/admin/settings",
                {
                    "_csrf_token": token,
                    "questions_per_quiz": value,
                },
                {
                    "FROM app_settings WHERE key": {"value": 10},
                    "AS n FROM categories WHERE is_active": {"n": 12},
                    "AS n FROM questions WHERE is_active": {"n": 32},
                },
            )
            self.assertEqual(response.status_code, 400, value)
            self.assertFalse(cursor.sql_containing("INSERT INTO app_settings"), value)


class AdminContentTests(AdminTestCase):
    def test_export_returns_the_reference_json_shape(self):
        self.sign_in()
        response, cursor = self.get(
            "/admin/content/export",
            {
                "q.correct_option, q.explanation": [
                    {
                        "id": 4,
                        "category": "Phishing",
                        "question_text": "Q",
                        "options": ["a", "b"],
                        "correct_option": 1,
                        "explanation": "E",
                        "question_type": "mcq",
                        "scenario_context": None,
                    }
                ],
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "application/json")
        self.assertIn("attachment", response.headers["Content-Disposition"])
        payload = json.loads(response.get_data(as_text=True))
        self.assertEqual(payload[0]["correct_index"], 1)
        self.assertEqual(payload[0]["question"], "Q")
        # The default export is the active bank; ?all=1 adds disabled questions.
        self.assertTrue(
            any(
                "q.is_active = TRUE" in sql
                for sql in cursor.sql_containing("scenario_context")
            )
        )
        backup, backup_cursor = self.get("/admin/content/export?all=1", {})
        self.assertEqual(backup.status_code, 200)
        self.assertFalse(
            any(
                "q.is_active = TRUE" in sql
                for sql in backup_cursor.sql_containing("scenario_context")
            )
        )

    def test_import_preview_shows_the_diff_without_writing(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/content/import",
            {
                "_csrf_token": token,
                "content_text": CONTENT_FILE.read_text(encoding="utf-8"),
            },
            {
                "SELECT id FROM categories": None,
                "SELECT id FROM questions WHERE id=%s": None,
                "lower(question_text)=lower(%s)": None,
            },
        )
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("Confirm this import", html)
        self.assertIn("<strong>32</strong> would be added", html)
        self.assertFalse(cursor.sql_containing("INSERT INTO questions"))
        self.assertFalse(cursor.sql_containing("INSERT INTO content_backups"))

    def test_import_apply_creates_questions_after_a_backup(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/content/import/apply",
            {
                "_csrf_token": token,
                "confirm": "apply",
                "content_text": CONTENT_FILE.read_text(encoding="utf-8"),
            },
            {
                "INSERT INTO content_backups": {
                    "id": 99,
                    "created_at": "2026-12-12 10:00:00",
                },
                "SELECT id FROM categories": None,
                "INSERT INTO categories": {"id": 20},
                "SELECT id FROM questions WHERE id=%s": None,
                "WHERE category_id=%s AND lower(question_text)": None,
                "INSERT INTO questions": {"id": 60},
                "INSERT INTO tags": {"id": 1},
                "AS n FROM questions WHERE is_active": {"n": 64},
                "AS n FROM questions": {"n": 76},
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("32 created", response.get_data(as_text=True))
        self.assertEqual(len(cursor.sql_containing("INSERT INTO questions")), 32)
        statements = [sql for sql, _ in cursor.calls]
        backup_at = next(
            i
            for i, sql in enumerate(statements)
            if "INSERT INTO content_backups" in sql
        )
        first_question = next(
            i for i, sql in enumerate(statements) if "INSERT INTO questions" in sql
        )
        self.assertLess(
            backup_at,
            first_question,
            "the automatic backup must happen before the writes",
        )

    def test_import_apply_without_confirmation_writes_nothing(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/content/import/apply",
            {
                "_csrf_token": token,
                "content_text": CONTENT_FILE.read_text(encoding="utf-8"),
            },
            {},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(cursor.calls)

    def test_import_rejects_invalid_json_without_writing(self):
        token = self.sign_in()
        response, cursor = self.post(
            "/admin/content/import",
            {
                "_csrf_token": token,
                "content_text": '{"broken": ',
            },
            {
                "AS n FROM questions WHERE is_active": {"n": 32},
                "AS n FROM questions": {"n": 44},
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Invalid JSON", response.get_data(as_text=True))
        self.assertFalse(cursor.sql_containing("INSERT INTO questions"))

    def test_import_apply_updates_an_existing_question_by_id(self):
        token = self.sign_in()
        payload = json.dumps(
            [
                {
                    "id": 4,
                    "category": "Phishing",
                    "question": "Updated question",
                    "options": ["a", "b"],
                    "correct_index": 0,
                    "explanation": "E",
                    "question_type": "mcq",
                    "scenario_context": None,
                }
            ]
        )
        response, cursor = self.post(
            "/admin/content/import/apply",
            {
                "_csrf_token": token,
                "confirm": "apply",
                "content_text": payload,
            },
            {
                "INSERT INTO content_backups": {
                    "id": 99,
                    "created_at": "2026-12-12 10:00:00",
                },
                "SELECT id FROM categories": {"id": 2},
                "SELECT id FROM questions WHERE id=%s": {"id": 4},
                "AS n FROM questions WHERE is_active": {"n": 32},
                "AS n FROM questions": {"n": 44},
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("1 updated", response.get_data(as_text=True))
        self.assertTrue(cursor.sql_containing("UPDATE questions SET"))
        self.assertFalse(cursor.sql_containing("INSERT INTO questions"))


if __name__ == "__main__":
    unittest.main()
