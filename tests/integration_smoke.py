"""Opt-in PostgreSQL-backed Flask integration test."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import psycopg

from app import create_app


def main():
    app = create_app({"TESTING": True, "SECRET_KEY": "local-integration-test"})
    client = app.test_client()

    for path in ("/health", "/", "/quiz", "/history"):
        response = client.get(path)
        assert response.status_code == 200, (path, response.status_code)
        print(f"GET {path}: {response.status_code}")

    with client.session_transaction() as session:
        token = session["_csrf_token"]

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, correct_option FROM questions "
                "WHERE is_active = TRUE ORDER BY id"
            )
            questions = cur.fetchall()

    form = {
        "_csrf_token": token,
        "participant_name": "Stage 1 Handoff Test",
    }
    for question_id, correct_option in questions:
        form[f"question_{question_id}"] = str(correct_option)

    submitted = client.post("/submit", data=form, follow_redirects=False)
    assert submitted.status_code == 302, submitted.status_code
    print("POST /submit:", submitted.status_code)

    result_path = submitted.headers["Location"]
    result = client.get(result_path)
    assert result.status_code == 200, result.status_code
    assert b"100" in result.data
    print("GET", result_path, ":", result.status_code)

    history = client.get("/history")
    assert history.status_code == 200
    assert b"Stage 1 Handoff Test" in history.data
    print("GET /history: attempt persisted")

    invalid_csrf = client.post("/submit", data={"participant_name": "Invalid CSRF"})
    assert invalid_csrf.status_code == 400
    print("Invalid CSRF rejected:", invalid_csrf.status_code)

    print("INTEGRATION_TESTS_PASSED; QUESTION_COUNT:", len(questions))


if __name__ == "__main__":
    if not os.environ.get("DATABASE_URL"):
        raise SystemExit("DATABASE_URL must be set before running this test.")
    main()
