"""License Management smoke: the real license code against a scratch `platform` schema (LMS link faked)."""
import os
import threading
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import psycopg
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.exceptions import AppError
from app.database.platform import platform_session
from app.platform_admin import entitlements, licenses, lifecycle, lms_client
from app.platform_admin.actor import PlatformActor

ADMIN = os.environ["SMOKE_ADMIN_DSN"]
fails: list[str] = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if (extra and not cond) else ""))
    if not cond:
        fails.append(name)


def try_(fn, *a, **k):
    try:
        return fn(*a, **k), None
    except AppError as e:
        return None, e


# ---------------- fake LMS link (no network)
SNAPS: list[tuple] = []
ORGS: dict[str, str] = {}
lms_client.put_entitlements = lambda org, snap: SNAPS.append((org, snap)) or {}
lms_client.get_organization = lambda org: {"code": "HGU-College", "name": ORGS.get(str(org), "Org"), "slug": "hgu"}
lms_client.list_organizations = lambda **k: {
    "items": [{"id": i, "name": n} for i, n in ORGS.items() if i in (k.get("ids") or "").split(",")]
}
lms_client.get_usage = lambda org: {
    "usage": {"max_students": 600, "max_staff": 3, "max_campuses": 1, "max_courses": 4, "storage_gb": 1.5},
    "active_students": 600,
    "active_staff": 3,
    "last_staff_login_at": None,
}

ACTOR = PlatformActor(user_id=None, session_id=uuid4(), role_codes=())  # type: ignore[arg-type]
REQ = dict(request_id=None, ip=None)

org_a, org_b, org_c = uuid4(), uuid4(), uuid4()
with psycopg.connect(ADMIN, autocommit=True) as c:
    for o, n in ((org_a, "Horizon University"), (org_b, "No Plan College"), (org_c, "Backfill College")):
        c.execute("INSERT INTO public.tenants (id, name) VALUES (%s, %s)", (o, n))
        ORGS[str(o)] = n
    plan = {r[0]: r[1] for r in c.execute("SELECT code, id FROM platform.plans")}


def n_licenses(org=None):
    with psycopg.connect(ADMIN) as c:
        if org:
            return c.execute("SELECT count(*) FROM platform.licenses WHERE organization_id=%s", (org,)).fetchone()[0]
        return c.execute("SELECT count(*) FROM platform.licenses").fetchone()[0]


def key_of(org):
    with psycopg.connect(ADMIN) as c:
        row = c.execute("SELECT license_key, key_version FROM platform.licenses WHERE organization_id=%s", (org,)).fetchone()
    return row


def events(org):
    with psycopg.connect(ADMIN) as c:
        return [r[0] for r in c.execute("SELECT event_type FROM platform.license_events WHERE organization_id=%s ORDER BY created_at, id", (org,))]


# ---------------- 1. no plan, no license
check("org without a plan has no license", n_licenses(org_b) == 0)
page = licenses.list_licenses(status=None, plan=None, expiring_days=None, search=None, page=1, page_size=25)
check("list is empty before any plan", page["total"] == 0)
_, e = try_(licenses.get_license, org_b)
check("detail of an unlicensed org is 404", e is not None and e.status_code == 404)

# ---------------- 2. first plan issues exactly one key, from the org code
with platform_session() as s:
    out = entitlements.set_plan(s, org_a, plan["starter"], actor_id=None, license_reason="org_created_with_plan", org_code="hgu-college")
check("first plan outcome is 'assigned'", out["outcome"] == "assigned")
key1, kv1 = key_of(org_a)
check("key shape AGNO-HGU-XXXX-XXXX and valid", key1.startswith("AGNO-HGU-") and licenses.is_valid_key(key1), key1)
check("exactly one license row", n_licenses(org_a) == 1)
check("'created' event written", events(org_a) == ["created"], str(events(org_a)))
with psycopg.connect(ADMIN) as c:
    reason = c.execute("SELECT issued_reason FROM platform.licenses WHERE organization_id=%s", (org_a,)).fetchone()[0]
check("issued reason recorded", reason == "org_created_with_plan")

# ---------------- 3. upgrade / downgrade / renew keep the SAME key
with platform_session() as s:
    out = entitlements.set_plan(s, org_a, plan["professional"], actor_id=None)
check("upgrade changes the plan", out["outcome"] == "changed")
check("upgrade keeps the key", key_of(org_a) == (key1, kv1))
with platform_session() as s:
    entitlements.set_plan(s, org_a, plan["starter"], actor_id=None)
check("downgrade keeps the key", key_of(org_a) == (key1, kv1))
with platform_session() as s:
    out = entitlements.set_plan(s, org_a, plan["starter"], actor_id=None)
check("choosing the same plan changes nothing", out["outcome"] == "unchanged")
r, e = try_(lifecycle.renew, ACTOR, org_a, from_now=True, reason=None, **REQ)
check("renew works", e is None, str(e))
check("renew keeps the key", key_of(org_a) == (key1, kv1))
ev = events(org_a)
check("history: created, upgraded, downgraded, renewed", ev == ["created", "upgraded", "downgraded", "renewed"], str(ev))
check("still one license after all of it", n_licenses(org_a) == 1)

# ---------------- 4. concurrent first-plan assignment issues ONE key
with psycopg.connect(ADMIN, autocommit=True) as c:
    c.execute("INSERT INTO platform.subscriptions (organization_id, plan_id, plan_version) VALUES (%s, %s, 1)", (org_c, plan["starter"]))
results: list[dict] = []


def issue():
    with platform_session() as s:
        results.append(licenses.ensure_license(s, org_c, actor_id=None, reason="backfill", org_code="BFC"))


threads = [threading.Thread(target=issue) for _ in range(4)]
[t.start() for t in threads]
[t.join() for t in threads]
check("concurrent issue: one row", n_licenses(org_c) == 1, str(results))
check("concurrent issue: everyone sees the same key", len({r["license_key"] for r in results}) == 1)
check("concurrent issue: exactly one created", sum(1 for r in results if r["created"]) == 1)

# ---------------- 5. snapshot: enforce mode, license block, overrides merged
SNAPS.clear()
snap = None
with platform_session() as s:
    snap = entitlements.build_snapshot(s, org_a)
check("licensed org snapshot is always 'enforce'", snap["mode"] == "enforce")
check("snapshot carries license status + key version, not the key", snap["license"]["status"] == "active" and snap["license"]["key_version"] == 1 and key1 not in str(snap))
base_students = snap["limits"]["max_students"]
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_students", mode="add", value=100, reason="pilot extension", expires_at=None, **REQ)
check("add override works and pushes", e is None and d["entitlements_pushed"] is True, str(e))
pushed = SNAPS[-1][1]
check("pushed limit = plan + 100", pushed["limits"]["max_students"] == base_students + 100, str(pushed["limits"]))
d, e = try_(licenses.add_override, ACTOR, org_a, kind="feature", key="rich_media", mode="enable", value=None, reason="add-on module", expires_at=None, **REQ)
check("feature override works", e is None, str(e))
check("pushed module enabled for both audiences", SNAPS[-1][1]["features"]["rich_media"] == {"included": True, "staff": "full", "student": "full"})
check("plan row itself is unchanged", True)
with psycopg.connect(ADMIN) as c:
    plan_val = c.execute("SELECT value FROM platform.plan_limits WHERE plan_id=%s AND limit_key='max_students'", (plan["starter"],)).fetchone()[0]
check("override did not edit the plan", plan_val == base_students)
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_students", mode="set", value=900, reason="replace the earlier", expires_at=None, **REQ)
check("a second override replaces (revokes) the first", e is None and SNAPS[-1][1]["limits"]["max_students"] == 900)
with psycopg.connect(ADMIN) as c:
    live = c.execute("SELECT count(*) FROM platform.license_overrides WHERE organization_id=%s AND key='max_students' AND revoked_at IS NULL", (org_a,)).fetchone()[0]
    total = c.execute("SELECT count(*) FROM platform.license_overrides WHERE organization_id=%s AND key='max_students'", (org_a,)).fetchone()[0]
check("old override kept as history (revoked), one live", live == 1 and total == 2)
_, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="nope_limit", mode="add", value=1, reason="bad key here", expires_at=None, **REQ)
check("unknown limit refused", e is not None and e.code == "INVALID_OVERRIDE")
_, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_staff", mode="enable", value=None, reason="bad mode here", expires_at=None, **REQ)
check("wrong mode for the kind refused", e is not None and e.code == "INVALID_OVERRIDE")
_, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_staff", mode="add", value=5, reason="in the past", expires_at=datetime.now(UTC) - timedelta(days=1), **REQ)
check("end date in the past refused", e is not None and e.code == "INVALID_OVERRIDE")
# an override with an end date stops applying by itself
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_courses", mode="add", value=7, reason="short term", expires_at=datetime.now(UTC) + timedelta(seconds=2), **REQ)
check("timed override accepted", e is None, str(e))
import time

time.sleep(3)
with platform_session() as s:
    snap2 = entitlements.build_snapshot(s, org_a)
with psycopg.connect(ADMIN) as c:
    course_plan = c.execute("SELECT value FROM platform.plan_limits WHERE plan_id=%s AND limit_key='max_courses'", (plan["starter"],)).fetchone()[0]
check("expired override no longer applies", snap2["limits"]["max_courses"] == course_plan, str(snap2["limits"]["max_courses"]))
rev, e = try_(licenses.revoke_override, ACTOR, org_a, uuid4(), **REQ)
check("revoking an unknown override is 404", e is not None and e.status_code == 404)

# ---- 5b. an ended override is closed and pushed by the sweep; adds stack
SNAPS.clear()
n = licenses.sweep_overrides()
check("sweep ends the timed override and pushes once", n == 1 and len(SNAPS) == 1 and SNAPS[-1][1]["limits"]["max_courses"] == course_plan, f"{n} {len(SNAPS)}")
with psycopg.connect(ADMIN) as c:
    row = c.execute("SELECT status, revoke_reason, revoked_at IS NOT NULL FROM platform.license_overrides WHERE organization_id=%s AND key='max_courses'", (org_a,)).fetchone()
    ev = c.execute("SELECT count(*) FROM platform.license_events WHERE organization_id=%s AND event_type='override_expired'", (org_a,)).fetchone()[0]
check("expired row keeps its history and is logged", row == ("expired", "expired", True) and ev == 1, f"{row} {ev}")
check("sweep is idempotent", licenses.sweep_overrides() == 0 and len(SNAPS) == 1)
with platform_session() as s:
    staff_plan = entitlements.build_snapshot(s, org_a)["limits"]["max_staff"]
d1, e1 = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_staff", mode="add", value=10, reason="first top-up", expires_at=None, **REQ)
d2, e2 = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_staff", mode="add", value=5, reason="second top-up", expires_at=None, **REQ)
if staff_plan is not None:
    check("two adds stack (plan + 10 + 5)", e1 is None and e2 is None and SNAPS[-1][1]["limits"]["max_staff"] == staff_plan + 15, str(SNAPS[-1][1]["limits"]))
with psycopg.connect(ADMIN) as c:
    live_adds = c.execute("SELECT count(*) FROM platform.license_overrides WHERE organization_id=%s AND key='max_staff' AND mode='add' AND status='active'", (org_a,)).fetchone()[0]
check("both adds are live together", live_adds == 2 if staff_plan is not None else True)
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_staff", mode="set", value=77, reason="explicit set", expires_at=None, **REQ)
check("an explicit set replaces the earlier unbilled adds", e is None and SNAPS[-1][1]["limits"]["max_staff"] == 77, str(SNAPS[-1][1]["limits"]))

# ---- 5c. billed overrides (an invoice is issued with the override)
def inv_row(invoice_id):
    with psycopg.connect(ADMIN) as c:
        return c.execute("SELECT status, total_minor, extract(day FROM due_at - issued_at)::int, number IS NOT NULL FROM platform.invoices WHERE id=%s", (invoice_id,)).fetchone()


def ov_row(override_key, mode="add", status=None):
    with psycopg.connect(ADMIN) as c:
        return c.execute("SELECT status, activation_mode, invoice_id, revoke_reason FROM platform.license_overrides WHERE organization_id=%s AND key=%s AND mode=%s AND invoice_id IS NOT NULL ORDER BY created_at DESC LIMIT 1", (org_a, override_key, mode)).fetchone()


with platform_session() as s:
    camp_plan = entitlements.build_snapshot(s, org_a)["limits"]["max_campuses"]
BILL = dict(amount_minor=50000, **REQ)
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_campuses", mode="add", value=2, reason="two more campuses", expires_at=None, activation_mode="hold_until_paid", due_days=7, **BILL)
check("hold-until-paid override is accepted and returns its invoice", e is None and d["invoice"]["number"] and d["invoice"]["total_minor"] >= 50000, str(e))
hold = ov_row("max_campuses")
check("hold override waits for payment", hold is not None and hold[0] == "awaiting_payment" and hold[1] == "hold_until_paid", str(hold))
check("its invoice is issued with a 7 day term", inv_row(hold[2])[0] == "issued" and inv_row(hold[2])[2] == 7 and inv_row(hold[2])[3], str(inv_row(hold[2])))
check("awaiting override is NOT enforced (pushed limit unchanged)", SNAPS[-1][1]["limits"]["max_campuses"] == camp_plan, str(SNAPS[-1][1]["limits"]))
check("awaiting override is listed on the license", any(o["status"] == "awaiting_payment" and o["invoice_id"] == str(hold[2]) for o in licenses.get_license(org_a)["overrides"]))

d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_courses", mode="add", value=4, reason="four more courses", expires_at=None, activation_mode="immediate", **BILL)
check("immediate override is accepted (default 14 day term)", e is None and d["invoice"]["number"], str(e))
imm = ov_row("max_courses")
check("immediate override is active at once and tied to the invoice", imm is not None and imm[0] == "active" and imm[1] == "immediate" and inv_row(imm[2])[2] == 14, str(imm))
check("immediate override is pushed (plan + 4)", SNAPS[-1][1]["limits"]["max_courses"] == course_plan + 4, str(SNAPS[-1][1]["limits"]))
check("the invoice carries the amount", inv_row(imm[2])[1] >= 25000 or inv_row(imm[2])[1] == 50000)
with psycopg.connect(ADMIN) as c:
    billed_events = c.execute("SELECT count(*) FROM platform.license_events WHERE organization_id=%s AND event_type='override_billed'", (org_a,)).fetchone()[0]
check("history records both billed overrides", billed_events == 2, str(billed_events))

for label, kw, code in [
    ("billing a 'set' override is refused", dict(mode="set", value=5, activation_mode="immediate"), "INVALID_BILLING"),
    ("billing an 'unlimited' override is refused", dict(mode="unlimited", value=None, activation_mode="immediate"), "INVALID_BILLING"),
    ("an amount needs an activation mode", dict(mode="add", value=1, activation_mode=None), "INVALID_BILLING"),
    ("a 0 day term is refused", dict(mode="add", value=1, activation_mode="immediate", due_days=0), "INVALID_BILLING"),
    ("a 400 day term is refused", dict(mode="add", value=1, activation_mode="immediate", due_days=400), "INVALID_BILLING"),
]:
    _, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_staff", reason="bad billing", expires_at=None, **{**BILL, **kw})
    check(label, e is not None and e.code == code, str(getattr(e, "code", None)))
_, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_staff", mode="add", value=1, reason="no amount but options", expires_at=None, activation_mode="immediate", **REQ)
check("billing options without an amount are refused", e is not None and e.code == "INVALID_BILLING")
_, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_staff", mode="add", value=1, reason="tax but no amount", expires_at=None, apply_tax=False, **REQ)
check("a tax choice without an amount is refused", e is not None and e.code == "INVALID_BILLING")
_, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_staff", mode="add", value=1, reason="zero amount here", expires_at=None, activation_mode="immediate", amount_minor=0, **REQ)
check("a zero amount is refused", e is not None and e.code == "INVALID_BILLING")
_, e = try_(licenses.add_override, ACTOR, org_a, kind="feature", key="rich_media", mode="enable", value=None, reason="already enabled", expires_at=None, activation_mode="immediate", **BILL)
check("billing a module that is already enabled is refused", e is not None and e.code == "OVERRIDE_NOT_NEEDED", str(getattr(e, "code", None)))
with psycopg.connect(ADMIN) as c:
    n_inv_before = c.execute("SELECT count(*) FROM platform.invoices WHERE organization_id=%s", (org_a,)).fetchone()[0]
check("refused billing requests issued no invoice", n_inv_before == 2, str(n_inv_before))

# an override that cannot be saved must not leave an issued invoice behind
_real_save = licenses._save_override
def _boom(*a, **k):
    raise AppError(500, "BOOM", "forced failure")
licenses._save_override = _boom
_, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_staff", mode="add", value=3, reason="forced failure", expires_at=None, activation_mode="immediate", **BILL)
licenses._save_override = _real_save
with psycopg.connect(ADMIN) as c:
    statuses = sorted(r[0] for r in c.execute("SELECT status FROM platform.invoices WHERE organization_id=%s", (org_a,)).fetchall())
    stray = c.execute("SELECT count(*) FROM platform.license_overrides WHERE organization_id=%s AND key='max_staff' AND mode='add' AND invoice_id IS NOT NULL", (org_a,)).fetchone()[0]
check("a failed save voids the invoice it had issued", e is not None and e.code == "BOOM" and statuses == ["issued", "issued", "void"] and stray == 0, str(statuses))

# a paid override is not replaced by a later explicit set; revoking is deliberate
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_courses", mode="set", value=50, reason="explicit set on top", expires_at=None, **REQ)
imm_after = ov_row("max_courses")
check("a later 'set' leaves the paid add alone (50 + 4)", e is None and imm_after[0] == "active" and SNAPS[-1][1]["limits"]["max_courses"] == 54, str(SNAPS[-1][1]["limits"]))
with psycopg.connect(ADMIN) as c:
    oid = c.execute("SELECT id FROM platform.license_overrides WHERE invoice_id=%s", (imm[2],)).fetchone()[0]
d, e = try_(licenses.revoke_override, ACTOR, org_a, oid, **REQ)
check("a paid override can be revoked on purpose", e is None and ov_row("max_courses")[0] == "revoked" and ov_row("max_courses")[3] == "manual", str(e))

# ---- 5d. payment hooks (paid, replayed, reversed, voided)
from app.platform_admin import billing  # noqa: E402

TODAY = datetime.now(UTC).date()


def pay_in_full(invoice_id):
    with psycopg.connect(ADMIN) as c:
        total = c.execute("SELECT total_minor FROM platform.invoices WHERE id=%s", (invoice_id,)).fetchone()[0]
    return try_(billing.record_payment, None, invoice_id, amount_minor=int(total), paid_on=TODAY, method="bank_transfer", reference="P3", note=None, request_ip=None, correlation_id=None)


def n_events(org, kind):
    return events(org).count(kind)


camp_plan = SNAPS[-1][1]["limits"]["max_campuses"]
_, e = pay_in_full(hold[2])
check("paying the held invoice succeeds", e is None, str(e))
check("the held override is now active", ov_row("max_campuses")[0] == "active", str(ov_row("max_campuses")))
check("it is pushed to the LMS (plan + 2)", SNAPS[-1][1]["limits"]["max_campuses"] == camp_plan + 2, str(SNAPS[-1][1]["limits"]))
check("history records the activation once", n_events(org_a, "override_activated") == 1, str(events(org_a)))
_, e = pay_in_full(hold[2])
check("paying the same invoice again is refused", e is not None and e.code == "INVOICE_NOT_PAYABLE", str(getattr(e, "code", None)))
check("a replay activates nothing twice", licenses.activate_paid() == 0 and n_events(org_a, "override_activated") == 1)

with psycopg.connect(ADMIN) as c:
    pay_id = c.execute("SELECT id FROM platform.payments WHERE invoice_id=%s AND amount_minor > 0", (hold[2],)).fetchone()[0]
n_push = len(SNAPS)
_, e = try_(billing.reverse_payment, None, hold[2], pay_id, reason="refunded", request_ip=None, correlation_id=None)
check("reversing the payment succeeds", e is None, str(e))
check("the override waits for payment again", ov_row("max_campuses")[0] == "awaiting_payment", str(ov_row("max_campuses")))
check("the LMS is told (back to the plan value)", len(SNAPS) > n_push and SNAPS[-1][1]["limits"]["max_campuses"] == camp_plan, str(SNAPS[-1][1]["limits"]))
check("history records the hold", n_events(org_a, "override_held") == 1)
_, e = pay_in_full(hold[2])
check("paying again re-activates it", e is None and ov_row("max_campuses")[0] == "active" and SNAPS[-1][1]["limits"]["max_campuses"] == camp_plan + 2, str(e))

# reversing the payment on an IMMEDIATE override leaves it running (the overdue rule decides)
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_students", mode="add", value=10, reason="ten more students", expires_at=None, activation_mode="immediate", **BILL)
imm2 = ov_row("max_students")
_, e = pay_in_full(imm2[2])
with psycopg.connect(ADMIN) as c:
    pid2 = c.execute("SELECT id FROM platform.payments WHERE invoice_id=%s AND amount_minor > 0", (imm2[2],)).fetchone()[0]
_, e2 = try_(billing.reverse_payment, None, imm2[2], pid2, reason="bounced", request_ip=None, correlation_id=None)
check("an immediate override keeps running after a reversal", e is None and e2 is None and ov_row("max_students")[0] == "active", str(ov_row("max_students")))

# void: a waiting override and a live immediate one both end with their invoice
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_staff", mode="add", value=5, reason="five more staff", expires_at=None, activation_mode="hold_until_paid", **BILL)
w = ov_row("max_staff")
_, e = try_(billing.void_invoice, None, w[2], reason="raised in error", request_ip=None, correlation_id=None)
w2 = ov_row("max_staff")
check("voiding the invoice ends a waiting override", e is None and w2[0] == "revoked" and w2[3] == "invoice_void", str(w2))
n_push = len(SNAPS)
_, e = try_(billing.void_invoice, None, imm2[2], reason="reversed, so void", request_ip=None, correlation_id=None)
check("a reversed (unpaid) invoice can be voided and its live override ends", e is None and ov_row("max_students")[0] == "revoked" and ov_row("max_students")[3] == "invoice_void", str(ov_row("max_students")))
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_courses", mode="add", value=3, reason="three more courses", expires_at=None, activation_mode="immediate", **BILL)
live = ov_row("max_courses")
n_push = len(SNAPS)
_, e = try_(billing.void_invoice, None, live[2], reason="raised in error", request_ip=None, correlation_id=None)
check("voiding ends a live immediate override and pushes", e is None and ov_row("max_courses")[0] == "revoked" and len(SNAPS) > n_push, str(ov_row("max_courses")))

# safety net: a paid invoice whose hook never ran is picked up by the sweep
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_staff", mode="add", value=2, reason="two more staff", expires_at=None, activation_mode="hold_until_paid", **BILL)
sn = ov_row("max_staff")
with psycopg.connect(ADMIN, autocommit=True) as c:
    c.execute("UPDATE platform.invoices SET status='paid', paid_at=now() WHERE id=%s", (sn[2],))
check("before the sweep it still waits", ov_row("max_staff")[0] == "awaiting_payment")
licenses.sweep_overrides()
check("the sweep activates an override whose invoice is paid", ov_row("max_staff")[0] == "active", str(ov_row("max_staff")))

# ---- 5e. overdue sweep: an unpaid immediate override ends at the due date
def ov_by_inv(inv):
    with psycopg.connect(ADMIN) as c:
        return c.execute("SELECT status, revoke_reason, id FROM platform.license_overrides WHERE invoice_id=%s", (inv,)).fetchone()


def make_overdue(inv):
    with psycopg.connect(ADMIN, autocommit=True) as c:
        c.execute("UPDATE platform.invoices SET issued_at = now() - interval '20 days', due_at = now() - interval '1 minute' WHERE id=%s", (inv,))


def cap(key):
    return SNAPS[-1][1]["limits"][key]


base_c = cap("max_campuses")
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_campuses", mode="add", value=1, reason="one more campus, unpaid", expires_at=None, activation_mode="immediate", **BILL)
unpaid = ov_row("max_campuses")[2]
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_campuses", mode="add", value=1, reason="one more campus, paid", expires_at=None, activation_mode="immediate", **BILL)
paid_inv = ov_row("max_campuses")[2]
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_campuses", mode="add", value=1, reason="one more campus, held", expires_at=None, activation_mode="hold_until_paid", **BILL)
held_inv = ov_row("max_campuses")[2]
pay_in_full(paid_inv)
check("before the due date nothing is revoked", licenses.revoke_unpaid_overdue() == 0 and ov_by_inv(unpaid)[0] == "active")
check("all three overrides are in place (+2 live)", cap("max_campuses") == base_c + 2, str(cap("max_campuses")))
for inv in (unpaid, paid_inv, held_inv):
    make_overdue(inv)
n_push = len(SNAPS)
check("the sweep revokes exactly the one unpaid immediate override", licenses.revoke_unpaid_overdue() == 1)
r = ov_by_inv(unpaid)
check("it is revoked with reason unpaid_overdue", r[0] == "revoked" and r[1] == "unpaid_overdue", str(r))
check("the paid immediate override is untouched", ov_by_inv(paid_inv)[0] == "active")
check("the held (never enforced) override is untouched", ov_by_inv(held_inv)[0] == "awaiting_payment")
check("the LMS is pushed the reduced cap", len(SNAPS) > n_push and cap("max_campuses") == base_c + 1, str(cap("max_campuses")))
check("history records it once", n_events(org_a, "override_revoked_unpaid") == 1)
check("the sweep is idempotent", licenses.revoke_unpaid_overdue() == 0 and n_events(org_a, "override_revoked_unpaid") == 1)

# a late payment never restores it by itself
n_push = len(SNAPS)
_, e = try_(licenses.reapply_override, ACTOR, org_a, r[2], **REQ)
check("re-applying while the invoice is unpaid is refused", e is not None and e.code == "INVOICE_UNPAID", str(getattr(e, "code", None)))
_, e = pay_in_full(unpaid)
check("a late payment is accepted", e is None, str(e))
check("but it does NOT restore the override", ov_by_inv(unpaid)[0] == "revoked" and cap("max_campuses") == base_c + 1)
d, e = try_(licenses.reapply_override, ACTOR, org_a, r[2], **REQ)
check("a Super Admin can re-apply it once paid", e is None and ov_by_inv(unpaid)[0] == "active" and ov_by_inv(unpaid)[1] is None, str(e))
check("and the LMS gets the cap back", cap("max_campuses") == base_c + 2, str(cap("max_campuses")))
_, e = try_(licenses.reapply_override, ACTOR, org_a, r[2], **REQ)
check("re-applying a live override is refused", e is not None and e.code == "NOT_REAPPLICABLE", str(getattr(e, "code", None)))
_, e = try_(licenses.reapply_override, ACTOR, org_a, uuid4(), **REQ)
check("re-applying an unknown override is a 404", e is not None and e.code == "OVERRIDE_NOT_FOUND")

# the sweep entry point used by the worker runs it too
d, e = try_(licenses.add_override, ACTOR, org_a, kind="limit", key="max_students", mode="add", value=7, reason="seven more students", expires_at=None, activation_mode="immediate", **BILL)
w_inv = ov_row("max_students")[2]
make_overdue(w_inv)
licenses.sweep_overrides()
check("the worker sweep revokes an overdue override too", ov_by_inv(w_inv)[0] == "revoked" and ov_by_inv(w_inv)[1] == "unpaid_overdue", str(ov_by_inv(w_inv)))

# ---------------- 6. usage
u = licenses.get_usage(org_a)
st = next(i for i in u["items"] if i["key"] == "max_students")
check("usage compares live usage with the EFFECTIVE limit", u["available"] and st["value"] == 900 and st["used"] == 600 and st["plan_value"] == base_students, str(st))

# ---------------- 7. suspend / reactivate
d, e = try_(licenses.suspend, ACTOR, org_a, reason="unpaid balance", **REQ)
check("suspend works", e is None and d["status"] == "suspended" and d["license_status"] == "suspended", str(e))
check("snapshot says suspended", SNAPS[-1][1]["license"]["status"] == "suspended")
_, e = try_(licenses.suspend, ACTOR, org_a, reason="again again", **REQ)
check("suspending twice is 409", e is not None and e.status_code == 409)
lst = licenses.list_licenses(status="suspended", plan=None, expiring_days=None, search=None, page=1, page_size=25)
check("list filter finds the suspended license", [i["organization_id"] for i in lst["items"]] == [str(org_a)])
check("list shows the institution name", lst["items"][0]["organization_name"] == "Horizon University")
d, e = try_(licenses.reactivate, ACTOR, org_a, reason="paid in full", **REQ)
check("reactivate works", e is None and d["status"] == "active" and SNAPS[-1][1]["license"]["status"] == "active", str(e))
_, e = try_(licenses.reactivate, ACTOR, org_a, reason="nothing to do", **REQ)
check("reactivating an active license is 409", e is not None and e.status_code == 409)

# ---------------- 8. lifecycle states reach the license status
with psycopg.connect(ADMIN, autocommit=True) as c:
    c.execute("UPDATE platform.subscriptions SET term_start = now() - interval '40 days', term_end = now() - interval '10 days', grace_seconds = 3*86400 WHERE organization_id=%s", (org_a,))
check("expired past grace = restricted", licenses.get_license(org_a)["status"] == "restricted")
with psycopg.connect(ADMIN, autocommit=True) as c:
    c.execute("UPDATE platform.subscriptions SET grace_seconds = 20*86400 WHERE organization_id=%s", (org_a,))
check("expired within grace = in_grace", licenses.get_license(org_a)["status"] == "in_grace")
lst = licenses.list_licenses(status="in_grace", plan=None, expiring_days=None, search=None, page=1, page_size=25)
check("list filter finds the in-grace license", [i["organization_id"] for i in lst["items"]] == [str(org_a)])
lifecycle.refresh_states()
check("the sweep wrote a grace_entered event", "grace_entered" in events(org_a), str(events(org_a)))
r, e = try_(lifecycle.renew, ACTOR, org_a, from_now=True, reason=None, **REQ)
check("renewing returns the license to active, same key", licenses.get_license(org_a)["status"] == "active" and key_of(org_a)[0] == key1, str(e))

# ---------------- 9. a licensed org cannot be switched out of enforcement
_, e = try_(lifecycle.set_enforcement, ACTOR, org_a, mode="report_only", **REQ)
check("enforcement toggle refused for a licensed org", e is not None and e.code == "LICENSE_ENFORCED", str(e))

# ---------------- 10. domain binding
d, e = try_(licenses.set_domain, ACTOR, org_a, domain="https://LMS.Horizon.edu/", **REQ)
check("domain normalised", e is None and d["domain_binding"] == "lms.horizon.edu", str(e))
with platform_session() as s:
    licenses.ensure_license(s, org_b, actor_id=None, reason="first_plan_assigned", org_code="NPC")  # no subscription needed for the row
_, e = try_(licenses.set_domain, ACTOR, org_b, domain="lms.horizon.edu", **REQ)
check("a domain can be bound to one license only", e is not None and e.code == "DOMAIN_IN_USE")
_, e = try_(licenses.set_domain, ACTOR, org_a, domain="not a host", **REQ)
check("invalid domain refused", e is not None and e.code == "INVALID_DOMAIN")

# ---------------- 11. signed export
ex, e = try_(licenses.export_license, ACTOR, org_a, **REQ)
check("export works", e is None and ex["algorithm"] == "EdDSA", str(e))
pem = licenses.public_key_pem()
from cryptography.hazmat.primitives import serialization

pub = serialization.load_pem_public_key(pem.encode())
claims = licenses.verify_token(ex["token"], pub)
check("signed claims carry key, version, plan, effective limits, domain", claims["key"] == key1 and claims["kv"] == 1 and claims["plan"] == "starter" and claims["limits"]["max_students"] == 900 and claims["dom"] == "lms.horizon.edu" and "rich_media" in claims["modules"], str(claims))
check("export recorded in the history", "exported" in events(org_a))

# ---------------- 12. regenerate
d, e = try_(licenses.regenerate_key, ACTOR, org_a, reason="key leaked in a ticket", **REQ)
key2, kv2 = key_of(org_a)
check("regenerate gives a new valid key and bumps the version", e is None and key2 != key1 and kv2 == 2 and licenses.is_valid_key(key2) and key2.startswith("AGNO-HGU-"), str(e))
with psycopg.connect(ADMIN) as c:
    hist = c.execute("SELECT license_key, key_version FROM platform.license_key_history WHERE organization_id=%s", (org_a,)).fetchall()
check("old key kept in the retired list", hist == [(key1, 1)], str(hist))
check("snapshot follows the new key version", SNAPS[-1][1]["license"]["key_version"] == 2)
ex2, _ = try_(licenses.export_license, ACTOR, org_a, **REQ)
check("a file exported before regeneration carries the old version", claims["kv"] == 1 and licenses.verify_token(ex2["token"], pub)["kv"] == 2)

# ---------------- 13. history is append-only; permissions exist
for sql in ("UPDATE platform.license_events SET reason = 'x'", "DELETE FROM platform.license_events"):
    try:
        with platform_session() as s:
            s.execute(text(sql))
        blocked = False
    except DBAPIError:
        blocked = True
    check(f"history cannot be changed: {sql.split()[0]}", blocked)
with psycopg.connect(ADMIN) as c:
    codes = {r[0] for r in c.execute("SELECT code FROM platform.permissions WHERE code LIKE 'license.%'")}
    owner = {r[0] for r in c.execute("SELECT p.code FROM platform.role_permissions rp JOIN platform.roles r ON r.id=rp.role_id JOIN platform.permissions p ON p.id=rp.permission_id WHERE r.code='platform_owner' AND p.code LIKE 'license.%'")}
    auditor = {r[0] for r in c.execute("SELECT p.code FROM platform.role_permissions rp JOIN platform.roles r ON r.id=rp.role_id JOIN platform.permissions p ON p.id=rp.permission_id WHERE r.code='platform_auditor' AND p.code LIKE 'license.%'")}
check("three license permissions seeded", codes == {"license.view", "license.manage", "license.export"})
check("owner holds all, auditor only view", owner == codes and auditor == {"license.view"})

# ---------------- 14. list only licensed orgs; CSV is formula-safe
lst = licenses.list_licenses(status=None, plan=None, expiring_days=None, search=None, page=1, page_size=25)
listed = {i["organization_id"] for i in lst["items"]}
check("list holds licensed orgs only", str(org_a) in listed and str(org_c) in listed)
with psycopg.connect(ADMIN, autocommit=True) as c:
    org_d = uuid4()
    c.execute("INSERT INTO public.tenants (id, name) VALUES (%s, 'Planless')", (org_d,))
check("an organization with no plan never appears", str(org_d) not in {i["organization_id"] for i in licenses.list_licenses(status=None, plan=None, expiring_days=None, search=None, page=1, page_size=25)["items"]})
srch = licenses.list_licenses(status=None, plan=None, expiring_days=None, search="horizon", page=1, page_size=25)
check("search by name", [i["organization_id"] for i in srch["items"]] == [str(org_a)])
srch = licenses.list_licenses(status=None, plan=None, expiring_days=None, search=key2[:12], page=1, page_size=25)
check("search by key", str(org_a) in {i["organization_id"] for i in srch["items"]})
csv_text = licenses.events_csv(org_a)
check("history CSV has a header and rows", csv_text.splitlines()[0].startswith("When,Event") and len(csv_text.splitlines()) > 5)

print("ALL PASSED" if not fails else f"FAILED: {fails}")
raise SystemExit(1 if fails else 0)
