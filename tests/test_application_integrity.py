import unittest
from unittest.mock import patch

from itsdangerous import URLSafeTimedSerializer

from app import create_app
from app.routes.main import SNAPSHOT_SALT, _valid_snapshot


class FakeCursor:
    def __init__(self):
        self.calls = []

    def execute(self, sql, params=None):
        self.calls.append((sql, params))

    def executemany(self, sql, params):
        self.calls.append((sql, list(params)))

    def fetchone(self):
        return {"id": 77}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeConnection:
    def __init__(self, cursor):
        self.cursor_value = cursor

    def cursor(self):
        return self.cursor_value

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def valid_question():
    return {
        "id": 4,
        "question_text": "A suspicious email asks for a password. What should you do?",
        "options": ["Reply with password", "Verify using an official channel"],
        "correct_option": 1,
        "explanation": "Never disclose passwords.",
        "question_type": "scenario",
        "scenario_context": None,
        "category_id": 2,
        "category_name": "Phishing",
    }


class ApplicationIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {"TESTING": True, "SECRET_KEY": "test-secret-for-integrity"}
        )
        self.client = self.app.test_client()

    def token(self, questions):
        serializer = URLSafeTimedSerializer(self.app.secret_key, salt=SNAPSHOT_SALT)
        return serializer.dumps(questions)

    def test_homepage_includes_active_categories_without_active_questions(self):
        class HomeCursor:
            def __init__(self):
                self.calls = []
                self.counts = iter([{"n": 15}, {"n": 32}, {"n": 8}])

            def execute(self, sql, params=None):
                self.calls.append(sql)

            def fetchall(self):
                return [
                    {"id": 143, "name": "test", "slug": "test", "question_count": 0}
                ]

            def fetchone(self):
                return next(self.counts)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        cursor = HomeCursor()
        with patch(
            "app.routes.main.get_db_connection", return_value=FakeConnection(cursor)
        ):
            response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Sign in to start learning", response.data)
        self.assertNotIn(b"Assessment topics", response.data)
        self.assertNotIn(b"test", response.data)
        self.assertIn("FROM categories c", cursor.calls[0])

    def test_snapshot_requires_all_typed_fields(self):
        question = valid_question()
        self.assertTrue(_valid_snapshot([question]))
        invalid = dict(question, correct_option=True)
        self.assertFalse(_valid_snapshot([invalid]))
        invalid = dict(question, category_name=[])
        self.assertFalse(_valid_snapshot([invalid]))
        self.assertFalse(_valid_snapshot([]))
        self.assertFalse(_valid_snapshot([question] * 2))

    def test_submission_grades_signed_snapshot_and_persists_anonymous_answer(self):
        q = valid_question()
        cursor = FakeCursor()
        with self.client.session_transaction() as session:
            session["_csrf_token"] = "csrf"
        learner = {
            "id": 12,
            "username": "learner",
            "display_name": "Learner",
            "role": "student",
        }
        with (
            patch("app.auth.current_user", return_value=learner),
            patch(
                "app.routes.main.get_db_connection", return_value=FakeConnection(cursor)
            ),
        ):
            response = self.client.post(
                "/submit",
                data={
                    "_csrf_token": "csrf",
                    "quiz_snapshot": self.token([q]),
                    "question_4": "1",
                },
            )
        self.assertEqual(response.status_code, 302)
        result_insert = next(
            x for x in cursor.calls if "INSERT INTO quiz_results" in x[0]
        )
        # participant, correct, total, correct, percent, user_id, quiz_id, passed, pass mark, seconds
        params = result_insert[1]
        self.assertEqual(
            params[:13],
            ("Learner", 1, 1, 1, 100, 12, None, None, None, None, True, True, True),
        )
        # The attempt carries its own single-use nonce and an unguessable result token.
        self.assertTrue(params[13])
        self.assertTrue(params[14])
        answer_insert = next(
            x for x in cursor.calls if "INSERT INTO result_answers" in x[0]
        )
        # question_id, selected_option, selected_options, answer_text, answer_json, is_correct
        self.assertEqual(answer_insert[1][0][1:7], (4, 1, [1], None, None, True))
        self.assertEqual(answer_insert[1][0][-1], "Phishing")

    def test_submission_rejects_extra_fields_and_invalid_answer(self):
        q = valid_question()
        with self.client.session_transaction() as session:
            session["_csrf_token"] = "csrf"
        learner = {
            "id": 12,
            "username": "learner",
            "display_name": "Learner",
            "role": "student",
        }
        with (
            patch("app.auth.current_user", return_value=learner),
            patch(
                "app.routes.main.get_db_connection",
                return_value=FakeConnection(FakeCursor()),
            ),
        ):
            extra = self.client.post(
                "/submit",
                data={
                    "_csrf_token": "csrf",
                    "quiz_snapshot": self.token([q]),
                    "question_4": "1",
                    "unexpected": "1",
                },
            )
            invalid = self.client.post(
                "/submit",
                data={
                    "_csrf_token": "csrf",
                    "quiz_snapshot": self.token([q]),
                    "question_4": "8",
                },
            )
        self.assertEqual(extra.status_code, 400)
        self.assertEqual(invalid.status_code, 400)

    def test_submission_rejects_duplicate_form_fields(self):
        from werkzeug.datastructures import MultiDict

        q = valid_question()
        with self.client.session_transaction() as session:
            session["_csrf_token"] = "csrf"
        data = MultiDict(
            [
                ("_csrf_token", "csrf"),
                ("quiz_snapshot", self.token([q])),
                ("question_4", "1"),
                ("question_4", "0"),
            ]
        )
        learner = {
            "id": 12,
            "username": "learner",
            "display_name": "Learner",
            "role": "student",
        }
        with (
            patch("app.auth.current_user", return_value=learner),
            patch(
                "app.routes.main.get_db_connection",
                return_value=FakeConnection(FakeCursor()),
            ),
        ):
            response = self.client.post("/submit", data=data)
        self.assertEqual(response.status_code, 400)

    def test_submission_rejects_invalid_csrf_and_tampered_snapshot(self):
        with self.client.session_transaction() as session:
            session["_csrf_token"] = "csrf"
        learner = {
            "id": 12,
            "username": "learner",
            "display_name": "Learner",
            "role": "student",
        }
        with patch("app.auth.current_user", return_value=learner):
            self.assertEqual(
                self.client.post(
                    "/submit", data={"_csrf_token": "wrong", "quiz_snapshot": "x"}
                ).status_code,
                400,
            )
            self.assertEqual(
                self.client.post(
                    "/submit", data={"_csrf_token": "csrf", "quiz_snapshot": "tampered"}
                ).status_code,
                400,
            )

    def test_guest_cannot_browse_courses_or_learning_content(self):
        for path in ("/courses", "/my-learning", "/academy", "/academy/1", "/quiz"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302, path)
            self.assertIn("/login", response.headers["Location"])

    def test_health_reports_database_connected_only_after_query_succeeds(self):
        with patch(
            "app.routes.main.get_db_connection",
            return_value=FakeConnection(FakeCursor()),
        ):
            response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json(), {"application": "ok", "database": "connected"}
        )

    def test_health_reports_database_unavailable_when_connection_fails(self):
        with patch(
            "app.routes.main.get_db_connection",
            side_effect=RuntimeError("database offline"),
        ):
            response = self.client.get("/health")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.get_json(), {"application": "ok", "database": "unavailable"}
        )

    def test_dashboard_legacy_url_redirects_to_saved_results(self):
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/history")


if __name__ == "__main__":
    unittest.main()
