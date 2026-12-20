"""PostgreSQL-backed LMS integration test; requires a disposable seeded database."""

import os
import re
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if os.environ.get("SECURELEARN_DISABLE_DOTENV", "").strip() != "1":
    load_dotenv(ROOT / ".env")

from app import create_app  # noqa: E402


def main():
    app = create_app({"TESTING": True, "SECRET_KEY": "local-integration-test"})
    client = app.test_client()

    for path in ("/health", "/", "/login"):
        response = client.get(path)
        assert response.status_code == 200, (path, response.status_code)
        print(f"GET {path}: {response.status_code}")

    # Guests can see the landing page, but not the course catalogue or learning content.
    for path in (
        "/courses",
        "/my-learning",
        "/academy",
        "/academy/1",
        "/quiz",
        "/quiz?category=phishing",
    ):
        response = client.get(path)
        assert (
            response.status_code == 302 and "/login" in response.headers["Location"]
        ), (path, response.status_code)
    print("ACCESS: guest restrictions enforced")

    with client.session_transaction() as session:
        csrf = session["_csrf_token"]
    signed_in = client.post(
        "/login",
        data={
            "_csrf_token": csrf,
            "username": os.environ.get("SECURELEARN_SMOKE_USERNAME", "student"),
            "password": os.environ.get(
                "SECURELEARN_SMOKE_PASSWORD", "Student-Demo-2026!"
            ),
        },
    )
    assert signed_in.status_code == 302, signed_in.status_code

    for path in ("/my-learning", "/courses/6", "/academy/1", "/history"):
        response = client.get(path)
        assert response.status_code == 200, (path, response.status_code)
        print(f"GET {path}: {response.status_code}")

    quiz = client.get("/quiz?category=phishing")
    assert quiz.status_code == 200
    html = quiz.get_data(as_text=True)
    token_match = re.search(r'name="quiz_snapshot"\s+value="([^"]+)"', html)
    ids = list(dict.fromkeys(re.findall(r'name="question_(\d+)"', html)))
    assert token_match and len(ids) == 4, (bool(token_match), len(ids))
    assert "Scenario" in html

    with client.session_transaction() as session:
        csrf = session["_csrf_token"]
    form = {"_csrf_token": csrf, "quiz_snapshot": token_match.group(1)}
    for qid in ids:
        form[f"question_{qid}"] = "0"
    submitted = client.post("/submit", data=form, follow_redirects=False)
    assert submitted.status_code == 302
    result = client.get(submitted.headers["Location"])
    assert result.status_code == 200
    for marker in (b"Answer review", b"Correct answer:", b"explanation"):
        assert marker.lower() in result.data.lower(), marker
    print("POST /submit and result: saved student attempt and answer review")

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM users WHERE username=%s",
            (os.environ.get("SECURELEARN_SMOKE_USERNAME", "student"),),
        )
        student_id = cur.fetchone()[0]
        cur.execute("""SELECT user_id,quiz_id,total_questions,participant_name
            FROM quiz_results ORDER BY id DESC LIMIT 1""")
        saved = cur.fetchone()
        cur.execute("""SELECT COUNT(*) FROM result_answers
            WHERE result_id=(SELECT MAX(id) FROM quiz_results)""")
        answer_count = cur.fetchone()[0]
    assert saved and saved[0] == student_id and saved[1] is not None
    assert saved[2] == 4 and answer_count == 4, (saved, answer_count)
    print("PERSISTENCE: signed-in attempt and four immutable answer snapshots saved")

    assert (
        client.post("/submit", data={"participant_name": "Invalid"}).status_code == 400
    )
    assert (
        client.post(
            "/submit", data={"_csrf_token": csrf, "quiz_snapshot": "tampered"}
        ).status_code
        == 400
    )
    extra = dict(form)
    extra["unexpected"] = "1"
    assert client.post("/submit", data=extra).status_code == 400
    print("SECURITY: invalid CSRF, tampered snapshots and unexpected fields rejected")

    anonymous_history = app.test_client().get("/history")
    assert anonymous_history.status_code == 302
    assert client.get("/dashboard").status_code == 302
    print("INTEGRATION_TESTS_PASSED")


if __name__ == "__main__":
    if not os.environ.get("DATABASE_URL"):
        raise SystemExit("DATABASE_URL must be set to a disposable database.")
    main()
