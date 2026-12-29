"""Check a running stack from the outside, through Nginx, as a visitor would.

Usage: python scripts/smoke_test.py [http://localhost:8080]

Needs only Python. It signs in with the demo accounts, so no OAuth keys are used. Run it on a fresh
copy: it creates a session and uses the sold-out "Tea in Silence" sample.
"""

import json
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080").rstrip("/")
failures = 0


def call(method, path, token=None, body=None):
    request = urllib.request.Request(BASE + path, method=method)
    request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(request, data, timeout=20) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, raw = error.code, error.read()
    try:
        return status, json.loads(raw)
    except ValueError:
        return status, raw.decode(errors="replace")


def check(name, passed, detail=""):
    global failures
    failures += not passed
    print(f"{'PASS' if passed else 'FAIL'}  {name}" + ("" if passed else f"  ->  {detail}"))


status, page = call("GET", "/")
check("The website loads", status == 200 and '<div id="root">' in page, status)
check("The API reference loads", call("GET", "/api/docs")[0] == 200)
status, catalog = call("GET", "/api/sessions?page_size=50")
check("The database is migrated and has sessions", status == 200 and catalog["count"] > 0, status)

tokens = {}
for role in ("user", "creator"):
    status, body = call("POST", "/api/auth/demo", body={"role": role})
    check(f"Demo {role} signs in without OAuth keys", status == 200, body)
    tokens[role] = body.get("access")
user, creator = tokens["user"], tokens["creator"]

for method, path in (
    ("GET", "/api/creator/overview"),
    ("GET", "/api/creator/bookings"),
    ("POST", "/api/creator/sessions"),
):
    status, _ = call(method, path, user, {} if method == "POST" else None)
    check(f"A normal user is refused: {method} {path}", status == 403, status)

starts = datetime.now(timezone.utc) + timedelta(days=30)
status, session = call("POST", "/api/creator/sessions", creator, {
    "title": "Smoke test session",
    "summary": "Made by the smoke test script.",
    "description": "Made by the smoke test script, and cancelled at the end.",
    "category": "meditation",
    "starts_at": starts.isoformat(),
    "duration_minutes": 30,
    "capacity": 1,
    "price_paise": 0,
    "status": "published",
})
check("A creator publishes a session", status == 201, session)
seat = {"session_id": session["id"]}
with ThreadPoolExecutor(5) as pool:
    codes = sorted(pool.map(lambda _: call("POST", "/api/bookings", user, seat)[0], range(5)))
check("Five booking requests at once take one seat", codes == [201, 409, 409, 409, 409], codes)
status, session = call("POST", f"/api/creator/sessions/{session['id']}/cancel", creator)
check("The creator cancels it", status == 200 and session["status"] == "cancelled", session)

tea = next(s for s in catalog["results"] if s["title"] == "Tea in Silence")
status, entry = call("POST", "/api/waitlist", user, {"session_id": tea["id"]})
check("The user joins the line for a full session", status == 201, entry)
status, body = call("PATCH", f"/api/creator/sessions/{tea['id']}", creator, {"capacity": 2})
check("The creator adds a seat", status == 200, body)
_, line = call("GET", "/api/waitlist", user)
check("The new seat is offered to the user", [e["status"] for e in line] == ["offered"], line)
status, booking = call("POST", "/api/bookings", user, {"session_id": tea["id"]})
check("The user claims it", status == 201 and booking["status"] == "confirmed", booking)

print(f"\n{failures} failed" if failures else "\nAll checks passed")
sys.exit(bool(failures))
