"""HTTP smoke test for a running local SecureLearn LMS instance."""

import http.cookiejar
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000"
USERNAME = os.environ.get("SECURELEARN_SMOKE_USERNAME", "student")
PASSWORD = os.environ.get("SECURELEARN_SMOKE_PASSWORD", "Student-Demo-2026!")


def opener_with_cookies():
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def get(opener, path):
    with opener.open(BASE_URL + path, timeout=8) as response:
        return response.status, response.read().decode("utf-8")


guest = opener_with_cookies()
health_status, health_body = get(guest, "/health")
assert health_status == 200, health_body
assert (
    '"database": "connected"' in health_body or '"database":"connected"' in health_body
)

home_status, home_body = get(guest, "/")
assert home_status == 200 and "SecureLearn" in home_body
for protected in (
    "/courses",
    "/my-learning",
    "/academy",
    "/quiz",
    "/quiz?category=phishing",
):
    try:
        get(guest, protected)
        raise AssertionError(f"Guest unexpectedly accessed {protected}")
    except urllib.error.HTTPError as error:
        assert error.code == 302 and "/login" in error.headers.get("Location", ""), (
            protected,
            error.code,
            error.headers.get("Location"),
        )

learner = opener_with_cookies()
login_status, login_html = get(learner, "/login")
assert login_status == 200
csrf = re.search(r'name="_csrf_token"\s+value="([^"]+)"', login_html)
assert csrf, "Login CSRF token missing"
payload = urllib.parse.urlencode(
    {
        "_csrf_token": csrf.group(1),
        "username": USERNAME,
        "password": PASSWORD,
    }
).encode()
request = urllib.request.Request(BASE_URL + "/login", data=payload)
with learner.open(request, timeout=8) as response:
    assert response.status in (200, 302)

for path in (
    "/my-learning",
    "/courses/6",
    "/academy/1",
    "/quiz?category=phishing",
    "/history",
):
    status, body = get(learner, path)
    assert status == 200, (path, status, body[:300])

print(
    "PASS: health, guest restrictions, sign-in, My Learning, course, lesson, quiz and results."
)
