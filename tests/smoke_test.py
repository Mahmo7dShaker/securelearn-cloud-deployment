"""HTTP smoke test for a running local SecureLearn instance."""
import json
import sys
import urllib.request

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000"


def get(path):
    with urllib.request.urlopen(BASE_URL + path, timeout=8) as response:
        return response.status, response.read().decode("utf-8")


health_status, health_body = get("/health")
assert health_status == 200, health_body
assert json.loads(health_body)["database"] == "connected"

home_status, home_body = get("/")
assert home_status == 200
assert "SecureLearn" in home_body

quiz_status, quiz_body = get("/quiz?category=phishing")
assert quiz_status == 200
assert 'name="_csrf_token"' in quiz_body
assert "Scenario" in quiz_body

history_status, _ = get("/history")
assert history_status == 200

print("PASS: health, home, quiz, scenario content, and history routes.")
