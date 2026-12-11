#!/usr/bin/env bash
exec python3 - "$@" <<'PY'
import json
import os
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


if len(sys.argv) != 2:
    print("FAIL usage: scripts/smoke.sh <url>")
    sys.exit(2)

origin = sys.argv[1].rstrip("/")
try:
    parsed = urlsplit(origin)
except ValueError:
    parsed = None
if (
    parsed is None
    or not parsed.hostname
    or parsed.username is not None
    or origin != f"{parsed.scheme}://{parsed.netloc}"
    or (parsed.scheme != "https" and not (
        parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1"}
    ))
):
    print("FAIL expected an HTTPS origin or a local HTTP origin")
    sys.exit(2)

opener = build_opener(NoRedirect)


def request(path, credentials=None):
    headers = {"Accept": "application/json"}
    body = None
    if credentials is not None:
        headers.update({"Content-Type": "application/json", "Origin": origin})
        body = json.dumps(credentials).encode()
    try:
        with opener.open(Request(origin + path, data=body, headers=headers), timeout=10) as response:
            return response.status, response.read(64 * 1024)
    except HTTPError as error:
        return error.code, b""
    except (OSError, ValueError):
        return 0, b""


def json_field(body, key):
    try:
        value = json.loads(body)
    except (ValueError, UnicodeError):
        return None
    return value.get(key) if isinstance(value, dict) else None


passed = True


def report(label, status, expected, body_ok=True):
    global passed
    ok = status == expected and body_ok
    result = "PASS" if ok else "FAIL"
    detail = f"HTTP {status}" if status else "request or configuration error"
    if status == expected and not body_ok:
        detail += ", unexpected response"
    print(f"{result} {label} ({detail})")
    passed &= ok


status, body = request("/api/health")
report("health", status, 200, json_field(body, "status") == "ok")
status, body = request("/")
report("login page", status, 200, b"Autentificare" in body)
status, _ = request("/api/dashboard/student")
report("protected route without session", status, 401)

for role in ("student", "secretary", "approver", "admin"):
    email = os.getenv("ADMIN_EMAIL") if role == "admin" else f"{role}@example.invalid"
    password = os.getenv(f"{role.upper()}_PASSWORD")
    status, body = request("/api/auth/login", {"email": email, "password": password}) if email and password else (0, b"")
    report(f"{role} login", status, 200, json_field(body, "role") == role)

sys.exit(0 if passed else 1)
PY
