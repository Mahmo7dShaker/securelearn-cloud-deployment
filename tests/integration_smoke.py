"""PostgreSQL-backed application integration test against a disposable database."""
import os
import re
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import psycopg
from app import create_app


def main():
    app = create_app({"TESTING": True, "SECRET_KEY": "local-integration-test"})
    client = app.test_client()
    for path in ("/health", "/", "/academy", "/academy/1", "/history"):
        response = client.get(path)
        assert response.status_code == 200, (path, response.status_code, response.get_data(as_text=True)[:300])
        print(f"GET {path}: {response.status_code}")
    academy = client.get("/academy")
    assert academy.get_data(as_text=True).count('class="module-card"') == 15

    selector = client.get("/quiz")
    assert selector.status_code == 200
    selector_html = selector.get_data(as_text=True)
    assert "Phishing" in selector_html and "Choose" in selector_html
    match = re.search(r'href="/quiz\?category=phishing"', selector_html)
    assert match, "Phishing category link missing"

    quiz = client.get("/quiz?category=phishing")
    assert quiz.status_code == 200
    html = quiz.get_data(as_text=True)
    token = re.search(r'name="quiz_snapshot"\s+value="([^"]+)"', html)
    ids = list(dict.fromkeys(re.findall(r'name="question_(\d+)"', html)))
    assert token and len(ids) == 4, (bool(token), len(ids))
    assert "Scenario" in html
    knowledge_quiz = client.get("/quiz?category=passwords")
    assert knowledge_quiz.status_code == 200
    assert b"Knowledge check" in knowledge_quiz.data
    print("GET category quizzes: short category-specific questions with accurate type labels")

    with client.session_transaction() as session:
        csrf = session["_csrf_token"]
    form = {"_csrf_token": csrf, "quiz_snapshot": token.group(1)}
    for qid in ids:
        form[f"question_{qid}"] = "0"
    submitted = client.post("/submit", data=form, follow_redirects=False)
    assert submitted.status_code == 302, submitted.status_code
    result = client.get(submitted.headers["Location"])
    assert result.status_code == 200
    for marker in (b"Answer review", b"Correct answer:", b"explanation"):
        assert marker.lower() in result.data.lower(), marker
    assert b"Learning recommendations" not in result.data
    print("POST /submit and result: score, counts and saved answer review")

    history = client.get("/history")
    assert history.status_code == 200
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        cur = conn.cursor()
        cur.execute("SELECT total_questions,score_percent,participant_name FROM quiz_results ORDER BY id DESC LIMIT 1")
        saved = cur.fetchone()
        cur.execute("SELECT COUNT(*) FROM result_answers ra JOIN quiz_results qr ON qr.id=ra.result_id WHERE qr.id=(SELECT MAX(id) FROM quiz_results)")
        answers = cur.fetchone()[0]
    assert saved and saved[0] == 4 and saved[2] == "Anonymous" and answers == 4, (saved, answers)
    print("PERSISTENCE: anonymous attempt and 4 immutable answer snapshots saved")

    # Reject invalid CSRF, a tampered token and extra form fields.
    assert client.post("/submit", data={"participant_name": "Invalid"}).status_code == 400
    assert client.post("/submit", data={"_csrf_token": csrf, "quiz_snapshot": "tampered"}).status_code == 400
    extra = dict(form)
    extra["unexpected"] = "1"
    assert client.post("/submit", data=extra).status_code == 400
    print("SECURITY: invalid CSRF, tampered snapshots and unexpected fields rejected")
    assert client.get("/dashboard").status_code == 302
    print("INTEGRATION_TESTS_PASSED")


if __name__ == "__main__":
    if not os.environ.get("DATABASE_URL"):
        raise SystemExit("DATABASE_URL must be set to a disposable database.")
    main()
