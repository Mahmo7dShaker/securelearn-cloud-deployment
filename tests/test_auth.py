"""Account tests that need no PostgreSQL: hashing, sign-in rules, roles and password change."""

import unittest
from unittest.mock import patch

from app import auth, create_app


class ScriptedCursor:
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
                    self._rows, self._one = list(value), (value[0] if value else None)
                elif value is None:
                    self._rows, self._one = [], None
                else:
                    self._rows, self._one = [value], value
                return
        self._rows, self._one = [], None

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


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor

    def cursor(self):
        return self._cursor

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


PASSWORD = "Correct-Horse-9"
HASH = auth.hash_password(PASSWORD)


def user_row(**overrides):
    row = {
        "id": 1,
        "username": "admin",
        "display_name": "Administrator",
        "role": "admin",
        "is_active": True,
        "password_hash": HASH,
        "failed_attempts": 0,
        "password_changed_at": None,
        "is_locked": False,
        "lock_seconds": 0,
    }
    row.update(overrides)
    return row


def connect_with(responses):
    cursor = ScriptedCursor(responses)
    return cursor, patch.object(
        auth, "get_db_connection", return_value=FakeConnection(cursor)
    )


class PasswordTests(unittest.TestCase):
    def test_hash_round_trip(self):
        hashed = auth.hash_password("Some-Password-1")
        self.assertNotIn("Some-Password-1", hashed)
        self.assertTrue(auth.verify_password(hashed, "Some-Password-1"))
        self.assertFalse(auth.verify_password(hashed, "some-password-1"))

    def test_broken_hash_is_not_a_match(self):
        self.assertFalse(auth.verify_password("not-a-hash", "anything"))
        self.assertFalse(auth.verify_password(None, "anything"))

    def test_unknown_username_costs_the_same_work(self):
        """The dummy hash must be a real hash, or an unknown user answers faster than a wrong password."""
        self.assertTrue(
            auth.verify_password(auth._DUMMY_HASH, "not-a-real-password-2f8c1d")
        )
        self.assertFalse(auth.verify_password(auth._DUMMY_HASH, "anything-else"))

    def test_policy(self):
        self.assertIn("at least 8", auth.password_problem("short1"))
        self.assertIn("digit", auth.password_problem("onlyletters"))
        self.assertIn("letter", auth.password_problem("12345678"))
        self.assertIn("Choose a password", auth.password_problem(""))
        self.assertIn("at most", auth.password_problem("a1" * 200))
        self.assertIsNone(auth.password_problem("Good-Pass-1"))


class AuthenticateTests(unittest.TestCase):
    def test_correct_password_signs_in_and_resets_the_counter(self):
        cursor, patch_ = connect_with({"FROM users WHERE lower(username)": user_row()})
        with patch_:
            user, error = auth.authenticate("admin", PASSWORD)
        self.assertIsNone(error)
        self.assertEqual(user["id"], 1)
        update = next(
            params for sql, params in cursor.calls if "failed_attempts = 0" in sql
        )
        self.assertEqual(update, (1,))

    def test_wrong_password_counts_against_the_account(self):
        cursor, patch_ = connect_with(
            {"FROM users WHERE lower(username)": user_row(failed_attempts=2)}
        )
        with patch_:
            user, error = auth.authenticate("admin", "wrong-password")
        self.assertIsNone(user)
        self.assertEqual(error, "Incorrect username or password.")
        update = next(
            params for sql, params in cursor.calls if "SET failed_attempts = %s" in sql
        )
        self.assertEqual(update, (3, 1))

    def test_fifth_failure_locks_the_account(self):
        cursor, patch_ = connect_with(
            {"FROM users WHERE lower(username)": user_row(failed_attempts=4)}
        )
        with patch_:
            _, error = auth.authenticate("admin", "wrong-password")
        self.assertIn("locked for 5 minutes", error)
        self.assertTrue(
            any("locked_until = CURRENT_TIMESTAMP" in sql for sql, _ in cursor.calls)
        )

    def test_a_locked_account_is_refused_even_with_the_right_password(self):
        cursor, patch_ = connect_with(
            {
                "FROM users WHERE lower(username)": user_row(
                    is_locked=True, lock_seconds=120
                )
            }
        )
        with patch_:
            user, error = auth.authenticate("admin", PASSWORD)
        self.assertIsNone(user)
        self.assertIn("120 seconds", error)
        self.assertFalse(any("failed_attempts = 0" in sql for sql, _ in cursor.calls))

    def test_disabled_account_is_refused(self):
        _, patch_ = connect_with(
            {"FROM users WHERE lower(username)": user_row(is_active=False)}
        )
        with patch_:
            user, error = auth.authenticate("admin", PASSWORD)
        self.assertIsNone(user)
        self.assertIn("disabled", error)

    def test_unknown_username_is_refused_without_revealing_that_it_is_unknown(self):
        _, patch_ = connect_with({"FROM users WHERE lower(username)": None})
        with patch_:
            user, error = auth.authenticate("nobody", PASSWORD)
        self.assertIsNone(user)
        self.assertEqual(error, "Incorrect username or password.")

    def test_empty_input_is_rejected_before_any_query(self):
        cursor, patch_ = connect_with({})
        with patch_:
            self.assertEqual(
                auth.authenticate("", "")[1], "Enter your username and password."
            )
        self.assertEqual(cursor.calls, [])


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SECRET_KEY": "auth-tests"})
        self.client = self.app.test_client()

    def test_sign_in_and_out(self):
        with self.app.test_request_context("/"):
            auth.sign_in(user_row())
            from flask import session

            self.assertEqual(session["user_id"], 1)
            self.assertIn("_csrf_token", session)
            auth.sign_out()
            self.assertNotIn("user_id", session)

    def test_safe_next_only_allows_local_paths(self):
        with self.app.test_request_context("/login"):
            from flask import url_for

            self.assertEqual(auth.safe_next("/admin/questions"), "/admin/questions")
            self.assertEqual(
                auth.safe_next("https://evil.example/x"), url_for("main.index")
            )
            self.assertEqual(auth.safe_next("//evil.example/x"), url_for("main.index"))
            self.assertEqual(auth.safe_next("/\\evil.example"), url_for("main.index"))
            self.assertEqual(auth.safe_next(None), url_for("main.index"))

    def test_login_page_and_sign_in_flow(self):
        cursor = ScriptedCursor({"FROM users WHERE lower(username)": user_row()})
        with self.client.session_transaction() as session:
            session["_csrf_token"] = "csrf"
        with patch.object(
            auth, "get_db_connection", return_value=FakeConnection(cursor)
        ):
            response = self.client.post(
                "/login",
                data={
                    "_csrf_token": "csrf",
                    "username": "admin",
                    "password": PASSWORD,
                },
            )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/admin/"))
        with self.client.session_transaction() as session:
            self.assertEqual(session["user_id"], 1)
            self.assertNotEqual(session["_csrf_token"], "csrf")

    def test_login_page_needs_a_form_token(self):
        response = self.client.post(
            "/login", data={"username": "admin", "password": PASSWORD}
        )
        self.assertEqual(response.status_code, 400)

    def test_failed_sign_in_keeps_the_visitor_anonymous(self):
        cursor = ScriptedCursor({"FROM users WHERE lower(username)": user_row()})
        with self.client.session_transaction() as session:
            session["_csrf_token"] = "csrf"
        with patch.object(
            auth, "get_db_connection", return_value=FakeConnection(cursor)
        ):
            response = self.client.post(
                "/login",
                data={
                    "_csrf_token": "csrf",
                    "username": "admin",
                    "password": "nope-nope-1",
                },
            )
        self.assertEqual(response.status_code, 401)
        with self.client.session_transaction() as session:
            self.assertNotIn("user_id", session)

    def test_password_change_rejects_a_wrong_current_password(self):
        cursor = ScriptedCursor(
            {
                "FROM users WHERE id": user_row(),
                "SELECT password_hash FROM users": {"password_hash": HASH},
            }
        )
        with self.client.session_transaction() as session:
            session["_csrf_token"] = "csrf"
            session["user_id"] = 1
        with (
            patch.object(
                auth, "get_db_connection", return_value=FakeConnection(cursor)
            ),
            patch(
                "app.routes.auth_routes.get_db_connection",
                return_value=FakeConnection(cursor),
            ),
        ):
            response = self.client.post(
                "/account/password",
                data={
                    "_csrf_token": "csrf",
                    "current_password": "wrong-one-1",
                    "new_password": "Brand-New-2",
                    "confirm_password": "Brand-New-2",
                },
            )
        self.assertEqual(response.status_code, 400)
        self.assertIn(
            "current password is not correct", response.get_data(as_text=True)
        )
        self.assertFalse(
            any("UPDATE users SET password_hash" in sql for sql, _ in cursor.calls)
        )

    def test_password_change_stores_a_new_hash(self):
        cursor = ScriptedCursor(
            {
                "FROM users WHERE id": user_row(),
                "SELECT password_hash FROM users": {"password_hash": HASH},
            }
        )
        with self.client.session_transaction() as session:
            session["_csrf_token"] = "csrf"
            session["user_id"] = 1
        with (
            patch.object(
                auth, "get_db_connection", return_value=FakeConnection(cursor)
            ),
            patch(
                "app.routes.auth_routes.get_db_connection",
                return_value=FakeConnection(cursor),
            ),
        ):
            response = self.client.post(
                "/account/password",
                data={
                    "_csrf_token": "csrf",
                    "current_password": PASSWORD,
                    "new_password": "Brand-New-2",
                    "confirm_password": "Brand-New-2",
                },
            )
        self.assertEqual(response.status_code, 302)
        update = next(
            params
            for sql, params in cursor.calls
            if "UPDATE users SET password_hash" in sql
        )
        self.assertTrue(auth.verify_password(update[0], "Brand-New-2"))
        self.assertEqual(update[1], 1)

    def test_password_change_rejects_a_mismatch(self):
        cursor = ScriptedCursor(
            {
                "FROM users WHERE id": user_row(),
                "SELECT password_hash FROM users": {"password_hash": HASH},
            }
        )
        with self.client.session_transaction() as session:
            session["_csrf_token"] = "csrf"
            session["user_id"] = 1
        with (
            patch.object(
                auth, "get_db_connection", return_value=FakeConnection(cursor)
            ),
            patch(
                "app.routes.auth_routes.get_db_connection",
                return_value=FakeConnection(cursor),
            ),
        ):
            response = self.client.post(
                "/account/password",
                data={
                    "_csrf_token": "csrf",
                    "current_password": PASSWORD,
                    "new_password": "Brand-New-2",
                    "confirm_password": "Brand-New-3",
                },
            )
        self.assertEqual(response.status_code, 400)
        self.assertIn("do not match", response.get_data(as_text=True))


class RoleTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SECRET_KEY": "role-tests"})
        self.client = self.app.test_client()

    def test_student_cannot_reach_account_management(self):
        student = {
            "id": 2,
            "username": "student",
            "display_name": "S",
            "role": "student",
            "is_active": True,
            "password_changed_at": None,
        }
        cursor = ScriptedCursor({"FROM users WHERE id": student})
        with self.client.session_transaction() as session:
            session["user_id"] = 2
        with patch.object(
            auth, "get_db_connection", return_value=FakeConnection(cursor)
        ):
            response = self.client.get("/admin/users")
        self.assertEqual(response.status_code, 403)

    def test_anonymous_history_request_goes_to_sign_in(self):
        response = self.client.get("/history")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_private_quiz_asks_anonymous_visitors_to_sign_in(self):
        quiz_row = {
            "id": 5,
            "slug": "private-quiz",
            "title": "Private",
            "description": "",
            "difficulty": "beginner",
            "is_public": False,
            "questions_per_quiz": 5,
            "category_id": 1,
            "category_name": "Phishing",
            "question_count": 3,
        }
        cursor = ScriptedCursor(
            {
                "FROM quizzes z": [quiz_row],
                "SELECT z.id": [quiz_row],
                "FROM app_settings": {"value": 10},
            }
        )
        with patch(
            "app.routes.main.get_db_connection", return_value=FakeConnection(cursor)
        ):
            response = self.client.get("/quiz?category=private-quiz")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])


if __name__ == "__main__":
    unittest.main()
