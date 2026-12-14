# ruff: noqa: E501  (long literal strings in a throwaway driver script)
"""Smoke of the five built Super Admin modules over HTTP. Run it against a SCRATCH database only:
it bootstraps an admin, signs in and creates a role, an invitation and email settings.
(Driver used in Phase 4: a throwaway DB `platform_smoke` + `uvicorn` on :8765, then `python scripts/smoke_five_modules.py`.)
"""

import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from typing import Any

BASE = "http://127.0.0.1:8765/api/v1"
PASSWORD = "Orchid-Violet-Lantern-47!"  # noqa: S105  (scratch database only, never a real account)
results: list[tuple[str, bool, str]] = []


def call(
    method: str,
    path: str,
    body: Any = None,
    token: str | None = None,
    extra: dict[str, str] | None = None,
) -> tuple[int, Any]:
    headers = {
        "Content-Type": "application/json",
        "X-Requested-With": "agnohire",
        "Origin": "http://localhost:5172",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    headers.update(extra or {})
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)  # noqa: S310
    try:
        with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310  (fixed local http base)
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"raw": raw[:200].decode(errors="replace")}


def check(name: str, ok: object, detail: object = "") -> None:
    results.append((name, bool(ok), str(detail)[:160]))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {detail}"))
    sys.stdout.flush()


def data(resp: tuple[int, Any]) -> Any:
    return (resp[1] or {}).get("data")


# wait for the API
for _ in range(60):
    try:
        if call("GET", "/health")[0] == 200:
            break
    except Exception:  # noqa: S110  (the API is still starting)
        pass
    time.sleep(1)

check("health", call("GET", "/health")[0] == 200)
check("unauthenticated is refused", call("GET", "/platform/users")[0] == 401)

# --- bootstrap + accept + login
out = subprocess.run(
    [sys.executable, "-m", "scripts.bootstrap_super_admin"], capture_output=True, text=True
)
m = re.search(r"#token=([^&\s]+)", out.stdout)
check("bootstrap issues a setup link", m is not None, out.stdout[-200:] + out.stderr[-200:])
if m is None:
    sys.exit("no setup link was issued")
token = m.group(1)
email = "smoke.admin@example.test"
import os  # noqa: E402

email = os.environ["AGNOHIRE_BOOTSTRAP_ADMIN_EMAIL"]
acc = call(
    "POST",
    "/invitations/accept",
    {"token": token, "full_name": "Smoke Admin", "password": PASSWORD},
)
check("accept invitation", acc[0] == 200, acc)
st, body = call("POST", "/platform/auth/login", {"email": email, "password": PASSWORD})
check("platform login", st == 200, body)
tok = data((st, body))["access_token"]

st, body = call("GET", "/platform/auth/me", token=tok)
me = data((st, body))
check(
    "me: platform_roles + permissions",
    st == 200 and me["platform_roles"] and len(me["permissions"]) > 10,
    body,
)
check(
    "me: no organization / workspace memberships",
    me["organizations"] == [] and me["workspaces"] == [],
)
perms = me["permissions"]

# --- dashboard
st, body = call("GET", "/platform/dashboard/summary", token=tok)
d = data((st, body))
check(
    "dashboard summary (platform + LMS counts)",
    st == 200 and "campuses" in d and d["organizations"]["total"] >= 1,
    body,
)
check("dashboard health", call("GET", "/platform/dashboard/health", token=tok)[0] == 200)

# --- organizations (read through the LMS link)
st, body = call("GET", "/platform/organizations", token=tok)
orgs = data((st, body))
check(
    "organizations list via LMS link", st == 200 and isinstance(orgs, list) and len(orgs) >= 1, body
)
if orgs:
    oid = orgs[0]["id"]
    st, body = call("GET", f"/platform/organizations/{oid}", token=tok)
    check("organization detail", st == 200 and "max_campuses" in data((st, body)), body)
    st, body = call("GET", f"/platform/organizations/{oid}/crm", token=tok)
    check("organization CRM profile", st == 200, body)

# --- platform users
st, body = call("GET", "/platform/users", token=tok)
users = data((st, body))
check("users list", st == 200 and any(u["email"] == email for u in users), body)
uid = next(u["id"] for u in users if u["email"] == email)
st, body = call("GET", f"/platform/users/{uid}", token=tok)
check(
    "user detail with effective permissions",
    st == 200 and data((st, body))["effective_permissions"],
    body,
)
st, body = call("GET", f"/platform/users/{uid}/sessions", token=tok)
check("user sessions list", st == 200 and len(data((st, body))) >= 1, body)

# --- roles & permissions
st, body = call("GET", "/platform/permissions", token=tok)
catalog = data((st, body))
check(
    "permission catalog",
    st == 200 and body["meta"]["total"] >= 50 and len(catalog) >= 1,
    body["meta"],
)
st, body = call("GET", "/platform/roles", token=tok)
roles = data((st, body))
check("roles list has built-in roles", st == 200 and any(r["is_system"] for r in roles), body)
st, body = call(
    "POST",
    "/platform/roles",
    {
        "code": "support_lead",
        "name": "Support Lead",
        "description": "smoke",
        "permission_codes": ["dashboard.view", "organization.view_all"],
    },
    token=tok,
    extra={"Idempotency-Key": str(__import__("uuid").uuid4())},
)
role = data((st, body))
check("create custom role", st == 201 and role["code"] == "support_lead", body)
rid = role["id"]
st, body = call("GET", f"/platform/roles/{rid}", token=tok)
check(
    "role detail",
    st == 200
    and sorted(data((st, body))["permissions"]) == ["dashboard.view", "organization.view_all"],
    body,
)
st, body = call(
    "PUT",
    f"/platform/roles/{rid}/permissions",
    {
        "permission_codes": ["dashboard.view", "organization.view_all", "user.view_all"],
        "version": role["version"],
    },
    token=tok,
)
check("set role permissions", st == 200, body)
role = data((st, body))
st, body = call(
    "PATCH",
    f"/platform/roles/{rid}",
    {"name": "Support Lead II", "version": role["version"]},
    token=tok,
)
check("rename custom role", st == 200 and data((st, body))["name"] == "Support Lead II", body)
sys_role = next(r for r in roles if r["is_system"])
st, body = call(
    "PATCH",
    f"/platform/roles/{sys_role['id']}",
    {"name": "Hacked", "version": sys_role["version"]},
    token=tok,
)
check("built-in role is read-only", st in (403, 409, 422), body)
st, body = call("GET", "/platform/authorization-history", token=tok)
check("authorization history shows the role events", st == 200 and len(data((st, body))) >= 1, body)

# --- invitations (platform staff)
st, body = call(
    "POST",
    "/platform/invitations",
    {"scope": "platform", "email": "colleague@example.test", "role_id": rid},
    token=tok,
    extra={"Idempotency-Key": str(__import__("uuid").uuid4())},
)
inv = data((st, body))
check("invite platform user", st == 201 and inv["status"] == "PENDING", body)
st, body = call(
    "POST",
    "/platform/invitations",
    {"scope": "organization", "email": "x@example.test", "role_id": rid},
    token=tok,
)
check("organization-scope invitation is refused here", st in (400, 422), body)
st, body = call("GET", "/platform/invitations", token=tok)
check(
    "invitations list",
    st == 200 and any(i["email"] == "colleague@example.test" for i in data((st, body))),
    body,
)
st, body = call("DELETE", f"/platform/roles/{rid}", token=tok)
check("role in use cannot be deleted", st in (409, 422), body)

# --- notification settings
st, body = call("GET", "/platform/notification-settings/email", token=tok)
check("email settings readable", st == 200, body)
st, body = call(
    "PUT",
    "/platform/notification-settings/email",
    {
        "host": "agnohire-lms-mailpit-1",
        "port": 1025,
        "security": "none",
        "mail_from": "no-reply@agnohire.local",
        "version": None,
    },
    token=tok,
)
check("save email settings", st == 200, body)
saved = data((st, body))
check(
    "settings never return a password",
    "password" not in json.dumps(saved).lower() or saved.get("has_password") in (False, None),
    saved,
)
st, body = call("POST", "/platform/notification-settings/email/test", token=tok)
check("send test email", st == 200, body)

# --- sign out
st, body = call("POST", "/platform/auth/logout", token=tok)
check("logout", st in (200, 204), body)

failed = [r for r in results if not r[1]]
print(f"\nRESULT: {len(results) - len(failed)} passed, {len(failed)} failed")
sys.exit(1 if failed else 0)
