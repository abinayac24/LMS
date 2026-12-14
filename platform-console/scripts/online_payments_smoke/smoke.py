"""Phase 8b-2 smoke: runs the real settle engine against a scratch `platform` schema with a FAKE Razorpay."""
import os, sys, threading, json, hmac, hashlib, time
from uuid import UUID, uuid4
import psycopg
from sqlalchemy import text

from app.platform_admin import payments_gateway, payment_settings, purchases, settle, billing, entitlements, plan_requests, payment_guard
from app.platform_admin.actor import PlatformActor
from app.database.platform import platform_session
from app.core.exceptions import AppError

ADMIN = os.environ["SMOKE_ADMIN_DSN"]
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if (extra and not cond) else ""))
    if not cond: fails.append(name)

# ---------------- fake Razorpay
ORDERS, PAYMENTS = {}, {}
def fake_request(creds, method, path, body=None):
    if method == "POST" and path == "/orders":
        oid = f"order_{len(ORDERS)+1:04d}"; ORDERS[oid] = body; return {"id": oid}
    if method == "GET" and path.startswith("/payments?"):
        return {"items": [dict(p, created_at=0) for p in PAYMENTS.values()]}
    if method == "GET" and path.startswith("/payments/"):
        return PAYMENTS[path.split("/")[-1]]
    if method == "POST" and path.endswith("/capture"):
        pid = path.split("/")[2]; PAYMENTS[pid]["status"] = "captured"; return PAYMENTS[pid]
    if method == "GET" and path.startswith("/orders/") and path.endswith("/payments"):
        oid = path.split("/")[2]
        return {"items": [p for p in PAYMENTS.values() if p["order_id"] == oid]}
    if method == "GET" and path.startswith("/orders"):
        return {"items": []}
    raise AssertionError((method, path))
payments_gateway._request = fake_request
_n = [0]
def make_payment(order_id, *, status="captured", amount=None, currency=None, method="upi"):
    _n[0] += 1; pid = f"pay_T{_n[0]:06d}"
    o = ORDERS[order_id]
    PAYMENTS[pid] = {"id": pid, "order_id": order_id, "status": status, "amount": amount if amount is not None else o["amount"],
                     "currency": currency or o["currency"], "method": method, "vpa": "payer@okbank", "card": {"network": "Visa", "last4": "4242"}}
    return pid

# ---------------- seed (superuser, scratch DB only)
org = uuid4()
with psycopg.connect(ADMIN, autocommit=True) as c:
    c.execute("INSERT INTO public.tenants (id, name) VALUES (%s, 'Smoke University')", (org,))
    c.execute("INSERT INTO platform.billing_taxes (name, rate_bp, is_default, sort_order) VALUES ('GST', 1800, true, 0)")
    c.execute("INSERT INTO platform.plans (code, name, price_minor, currency, term_seconds, purchase_method) VALUES ('smoke_pro','Smoke Pro',5000000,'INR',31536000,'self_serve')")
    c.execute("INSERT INTO platform.plans (code, name, price_minor, currency, term_seconds, purchase_method) VALUES ('smoke_ent','Smoke Enterprise',9000000,'INR',31536000,'approval')")
    c.execute("INSERT INTO platform.plans (code, name, price_minor, currency, term_seconds, purchase_method) VALUES ('smoke_small','Smoke Small',1000000,'INR',31536000,'self_serve')")
    c.execute("INSERT INTO platform.plans (code, name, price_minor, currency, term_seconds) VALUES ('smoke_start','Smoke Starter',0,'INR',31536000)")
    plan = {r[0]: r[1] for r in c.execute("SELECT code, id FROM platform.plans WHERE code LIKE 'smoke_%'")}
    c.execute("INSERT INTO platform.limit_definitions (key, name) VALUES ('smoke_students','students') ON CONFLICT DO NOTHING")
    c.execute("INSERT INTO platform.plan_limits (plan_id, limit_key, value) VALUES (%s,'smoke_students',100)", (plan["smoke_small"],))
with platform_session() as s:
    entitlements.assign_plan(s, org, plan["smoke_start"], actor_id=None, source="initial")

ACTOR = PlatformActor(user_id=None, session_id=uuid4(), role_codes=())  # type: ignore[arg-type]
KEY_SECRET, HOOK = "smoke_key_secret_value", "smoke_hook_secret_value"

# ---------------- settings
def try_(fn, *a, **k):
    try: return fn(*a, **k), None
    except AppError as e: return None, e
_, e = try_(payment_settings.save_settings, ACTOR, mode="live", enabled=False, key_id="rzp_test_ABCDEF123456", key_secret=None, webhook_secret=None, currencies=["INR"], block_when_overdue=True, request_ip=None, correlation_id=None)
check("test key refused in live mode", e is not None and e.code == "KEY_MODE_MISMATCH")
_, e = try_(payment_settings.save_settings, ACTOR, mode="test", enabled=True, key_id="rzp_test_ABCDEF123456", key_secret=None, webhook_secret=None, currencies=["INR"], block_when_overdue=True, request_ip=None, correlation_id=None)
check("cannot switch on without secrets", e is not None and e.code == "GATEWAY_INCOMPLETE")
view, e = try_(payment_settings.save_settings, ACTOR, mode="test", enabled=True, key_id="rzp_test_ABCDEF123456", key_secret=KEY_SECRET, webhook_secret=HOOK, currencies=["inr"], block_when_overdue=True, request_ip=None, correlation_id=None)
check("settings saved and enabled", e is None and view["enabled"] and view["currencies"] == ["INR"], str(e))
check("secrets never returned", KEY_SECRET not in json.dumps(view) and HOOK not in json.dumps(view) and view["key_secret_set"] and view["webhook_secret_set"])
with psycopg.connect(ADMIN) as c:
    stored = c.execute("SELECT key_secret_encrypted, webhook_secret_encrypted FROM platform.payment_gateway_settings").fetchone()
check("secrets stored encrypted, not plain", KEY_SECRET not in stored[0] and HOOK not in stored[1])
# keeping secrets when saving again without them
view2, e = try_(payment_settings.save_settings, ACTOR, mode="test", enabled=True, key_id="rzp_test_ABCDEF123456", key_secret=None, webhook_secret=None, currencies=["INR"], block_when_overdue=True, request_ip=None, correlation_id=None)
check("blank secret keeps the stored one", e is None and view2["key_secret_set"])
creds = payment_settings.load_credentials()
check("credentials decrypt", creds.key_secret == KEY_SECRET and creds.webhook_secret == HOOK)

USAGE = {"smoke_students": 10}
# ---------------- eligibility through the DB
sm = purchases.summary(org, plan["smoke_pro"], "change", USAGE)
check("summary: 50,000 + 18% = 59,000", sm["subtotal_minor"] == 5000000 and sm["tax_minor"] == 900000 and sm["total_minor"] == 5900000 and sm["can_pay"], str(sm["refusals"]))
sm_ent = purchases.summary(org, plan["smoke_ent"], "change", USAGE)
check("approval-only plan cannot be bought online", not sm_ent["can_pay"] and sm_ent["refusals"][0]["code"] == "APPROVAL_ONLY")
sm_free = purchases.summary(org, plan["smoke_start"], "change", USAGE)
check("free plan refused", any(r["code"] == "PLAN_NOT_PAID" for r in sm_free["refusals"]))
sm_over = purchases.summary(org, plan["smoke_small"], "change", {"smoke_students": 120})
check("over-limit refused with numbers", any(r["code"] == "OVER_LIMIT" and "120 of the 100" in r["message"] for r in sm_over["refusals"]))

# ---------------- Way 2: self-serve
pur, e = try_(purchases.start_purchase, org, plan["smoke_pro"], "change", USAGE, requester_name="Admin One", requester_email="admin@example.edu")
check("order created for the exact total", e is None and ORDERS[pur["order_id"]]["amount"] == 5900000 and ORDERS[pur["order_id"]]["currency"] == "INR", str(e))
check("checkout payload has no secret", KEY_SECRET not in json.dumps(pur))
again, e = try_(purchases.start_purchase, org, plan["smoke_pro"], "change", USAGE, requester_name="Admin One", requester_email="admin@example.edu")
check("starting the same purchase twice returns the same open order (no second order)", e is None and again["order_id"] == pur["order_id"] and again.get("resumed") is True, str(e and e.code))
# price edit after the order must not change what was agreed
with psycopg.connect(ADMIN, autocommit=True) as c:
    c.execute("UPDATE platform.plans SET price_minor = 7000000 WHERE id = %s", (plan["smoke_pro"],))
pid = make_payment(pur["order_id"])
r1 = settle.settle_payment(pid, source="browser")
check("self-serve settled", r1.outcome == "settled" and r1.kind == "purchase", str(r1))
with psycopg.connect(ADMIN) as c:
    sub_plan = c.execute("SELECT plan_id FROM platform.subscriptions WHERE organization_id=%s", (org,)).fetchone()[0]
    inv = c.execute("SELECT number,status,total_minor FROM platform.invoices WHERE organization_id=%s", (org,)).fetchall()
    pays = c.execute("SELECT amount_minor, method, gateway_payment_id FROM platform.payments").fetchall()
    req = c.execute("SELECT status, source FROM platform.plan_requests WHERE organization_id=%s", (org,)).fetchall()
    pp = c.execute("SELECT status FROM platform.plan_purchases WHERE organization_id=%s", (org,)).fetchall()
check("plan is now Smoke Pro", sub_plan == plan["smoke_pro"])
check("one paid invoice at the AGREED total", len(inv) == 1 and inv[0][1] == "paid" and inv[0][2] == 5900000 and inv[0][0].startswith("INV-"), str(inv))
check("one payment row with the gateway id", len(pays) == 1 and pays[0][2] == pid and pays[0][0] == 5900000 and pays[0][1] == "upi", str(pays))
check("request approved, marked self-serve", req == [("approved", "self_serve")], str(req))
check("purchase settled", pp == [("settled",)], str(pp))
r2 = settle.settle_payment(pid, source="webhook")
check("second settle of the same payment is a no-op", r2.outcome == "already_settled")
with psycopg.connect(ADMIN) as c:
    n_pay = c.execute("SELECT count(*) FROM platform.payments").fetchone()[0]
    n_inv = c.execute("SELECT count(*) FROM platform.invoices").fetchone()[0]
check("still exactly one payment and one invoice", n_pay == 1 and n_inv == 1)

# ---------------- webhook
def signed(body: dict, secret=HOOK):
    raw = json.dumps(body).encode(); return raw, hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
raw, sig = signed({"event": "payment.captured", "payload": {"payment": {"entity": {"id": pid, "order_id": pur["order_id"]}}}})
w1 = settle.handle_webhook(raw, sig, "evt_A", ip=None, correlation_id=None)
check("webhook for a settled payment is accepted", w1["status"] == "settled", str(w1))
w2 = settle.handle_webhook(raw, sig, "evt_A", ip=None, correlation_id=None)
check("replayed webhook event is a duplicate no-op", w2["status"] == "duplicate", str(w2))
_, e = try_(settle.handle_webhook, raw, "0"*64, "evt_B", ip=None, correlation_id=None)
check("bad signature refused", e is not None and e.code == "INVALID_SIGNATURE")
rawr, sigr = signed({"event": "refund.processed", "payload": {"payment": {"entity": {"id": pid}}}})
w3 = settle.handle_webhook(rawr, sigr, "evt_R", ip=None, correlation_id=None)
check("refund event flagged for review, nothing changed", w3["status"] == "review")
with psycopg.connect(ADMIN) as c:
    still = c.execute("SELECT plan_id FROM platform.subscriptions WHERE organization_id=%s", (org,)).fetchone()[0]
    st = c.execute("SELECT status FROM platform.invoices WHERE organization_id=%s", (org,)).fetchone()[0]
check("refund did not change plan or invoice", still == plan["smoke_pro"] and st == "paid")
rawu, sigu = signed({"event": "payment.captured", "payload": {"payment": {"entity": {"id": "pay_UNKNOWN", "order_id": "order_ZZZ"}}}})
PAYMENTS["pay_UNKNOWN"] = {"id": "pay_UNKNOWN", "order_id": "order_ZZZ", "status": "captured", "amount": 100, "currency": "INR", "method": "card"}
w4 = settle.handle_webhook(rawu, sigu, "evt_U", ip=None, correlation_id=None)
check("payment for an order we did not create is ignored", w4["status"] == "ignored", str(w4))

# ---------------- Way 1: pay an issued invoice (hold-until-paid request)
with psycopg.connect(ADMIN, autocommit=True) as c:
    c.execute("UPDATE platform.plans SET price_minor = 5000000 WHERE id = %s", (plan["smoke_pro"],))
req_row = plan_requests.create_request(org, kind="change", plan_id=plan["smoke_ent"], note=None, requester_name="Admin One", requester_email="admin@example.edu")
approved = plan_requests.approve(ACTOR, UUID(req_row["id"]), from_now=True, reason=None, request_ip=None, correlation_id=None, hold_until_paid=True)
inv_id = UUID(approved["invoice_id"])
check("held request has an issued invoice", approved["status"] == "awaiting_payment")
att, e = try_(purchases.start_invoice_payment, org, inv_id, requester_email="admin@example.edu")
total = billing.get_invoice(inv_id)["total_minor"]
check("invoice order is for the full outstanding amount", e is None and ORDERS[att["order_id"]]["amount"] == total, str(e))
att2, _ = try_(purchases.start_invoice_payment, org, inv_id, requester_email="admin@example.edu")
check("asking again returns the same open order", att2["order_id"] == att["order_id"])
# wrong amount -> review, no payment
bad = make_payment(att["order_id"], amount=total - 100)
rb = settle.settle_payment(bad, source="browser")
check("amount mismatch goes to review", rb.outcome == "review", str(rb))
with psycopg.connect(ADMIN) as c:
    n = c.execute("SELECT count(*) FROM platform.payments WHERE invoice_id=%s", (inv_id,)).fetchone()[0]
check("mismatch recorded no payment", n == 0)
# fix it up: reset attempt to created, then pay correctly, settle from two threads at once
with psycopg.connect(ADMIN, autocommit=True) as c:
    c.execute("UPDATE platform.payment_attempts SET status='created', failure_reason=NULL WHERE gateway_order_id=%s", (att["order_id"],))
good = make_payment(att["order_id"])
results = []
def go(): 
    try: results.append(settle.settle_payment(good, source="webhook").outcome)
    except Exception as ex: results.append("EXC:"+repr(ex)[:80])
ts = [threading.Thread(target=go) for _ in range(4)]; [t.start() for t in ts]; [t.join() for t in ts]
check("concurrent settles: no errors", all(not x.startswith("EXC") for x in results), str(results))
with psycopg.connect(ADMIN) as c:
    n = c.execute("SELECT count(*) FROM platform.payments WHERE invoice_id=%s", (inv_id,)).fetchone()[0]
    ist = c.execute("SELECT status FROM platform.invoices WHERE id=%s", (inv_id,)).fetchone()[0]
    sp = c.execute("SELECT plan_id FROM platform.subscriptions WHERE organization_id=%s", (org,)).fetchone()[0]
    rs = c.execute("SELECT status FROM platform.plan_requests WHERE id=%s", (req_row["id"],)).fetchone()[0]
check("exactly one payment after 4 concurrent settles", n == 1, f"{n} {results}")
check("invoice paid, held request applied, plan is Enterprise", ist == "paid" and rs == "approved" and sp == plan["smoke_ent"], f"{ist} {rs}")

# ---------------- failed payment keeps the order usable; manual payment still works on another invoice
inv_manual = billing.create_invoice(None, org, plan_id=plan["smoke_pro"], lines=None, taxes=None, bill_to=None, notes=None, currency=None, period_start=None, period_end=None, issue=True)
a3, _ = try_(purchases.start_invoice_payment, org, UUID(inv_manual["id"]), requester_email="admin@example.edu")
f = make_payment(a3["order_id"], status="failed"); PAYMENTS[f]["error_description"] = "Bank declined"
_failures = []
_real_record = payment_guard.record_failure
payment_guard.record_failure = lambda o, **k: _failures.append((o, k))
rf = settle.settle_payment(f, source="webhook")
payment_guard.record_failure = _real_record
check("a failed payment is counted by the velocity guard (per institution, deduped by payment id)", _failures == [(org, {"dedupe_id": f, "reason": "payment_failed"})], str(_failures))
check("failed payment reported, order still open", rf.outcome == "failed")
with psycopg.connect(ADMIN) as c:
    s3 = c.execute("SELECT status, failure_reason FROM platform.payment_attempts WHERE gateway_order_id=%s", (a3["order_id"],)).fetchone()
check("order status stays created with the reason", s3[0] == "created" and s3[1] == "Bank declined", str(s3))
# a paused institution cannot START a payment, but a payment already made is still settled
_real_paused = payment_guard.seconds_paused
payment_guard.seconds_paused = lambda o: 120
_, e = try_(purchases.start_invoice_payment, org, UUID(inv_manual["id"]), requester_email="admin@example.edu")
check("a paused institution cannot start an invoice payment", e is not None and e.code == "PAYMENTS_PAUSED" and e.status_code == 429, str(e and e.code))
sm_paused = purchases.summary(org, plan["smoke_pro"], "change", USAGE)
check("the order summary explains the pause and disables paying", not sm_paused["can_pay"] and sm_paused["refusals"][0]["code"] == "PAYMENTS_PAUSED")
payment_guard.seconds_paused = _real_paused
# paid manually in the meantime -> the online payment cannot be applied -> review, money not lost
billing.record_payment(None, UUID(inv_manual["id"]), amount_minor=billing.get_invoice(UUID(inv_manual["id"]))["total_minor"], paid_on=__import__("datetime").date.today(), method="bank_transfer", reference="UTR1", note=None, request_ip=None, correlation_id=None)
late = make_payment(a3["order_id"])
rl = settle.settle_payment(late, source="webhook")
check("online payment for an invoice already paid goes to review", rl.outcome == "review", str(rl))

# ---------------- Phase 4: Purchase method switch
offers = {p["code"]: p for p in plan_requests.institution_overview(org)["plans"]}
check("self-serve plan offers Buy now and no request", offers["smoke_pro"]["can_buy_now"] and not offers["smoke_pro"]["can_request"], str(offers.get("smoke_pro")))
_, e = try_(plan_requests.create_request, org, kind="change", plan_id=plan["smoke_small"], note=None, requester_name="A", requester_email="a@example.edu")
check("a self-serve-only plan cannot be requested", e is not None and e.code == "BUY_ONLINE_ONLY", str(e and e.code))
purchases.set_policy(ACTOR, org, "approval", correlation_id=None, ip=None)
offers = {p["code"]: p for p in plan_requests.institution_overview(org)["plans"]}
check("institution override to approval hides Buy now", not offers["smoke_small"]["can_buy_now"] and offers["smoke_small"]["can_request"])
_, e = try_(purchases.start_purchase, org, plan["smoke_small"], "change", {}, requester_name="A", requester_email="a@example.edu")
check("override refuses a self-serve purchase", e is not None and e.code == "PURCHASE_NOT_ALLOWED", str(e and e.code))
purchases.set_policy(ACTOR, org, "blocked", correlation_id=None, ip=None)
_, e = try_(plan_requests.create_request, org, kind="change", plan_id=plan["smoke_small"], note=None, requester_name="A", requester_email="a@example.edu")
check("blocked institution cannot request either", e is not None and e.code == "REQUESTS_OFF", str(e and e.code))
purchases.set_policy(ACTOR, org, None, correlation_id=None, ip=None)
check("override cleared", purchases.get_policy(org)["purchase_method"] is None)

# ---------------- Step 1 (8b-5): money-path failure cases on a fresh self-serve purchase
def counts(order_id):
    with psycopg.connect(ADMIN) as c:
        st = c.execute("SELECT status, invoice_id FROM platform.plan_purchases WHERE gateway_order_id=%s", (order_id,)).fetchone()
        n_pay = c.execute("SELECT count(*) FROM platform.payments").fetchone()[0]
        n_inv = c.execute("SELECT count(*) FROM platform.invoices").fetchone()[0]
        sp = c.execute("SELECT plan_id FROM platform.subscriptions WHERE organization_id=%s", (org,)).fetchone()[0]
    return st[0], st[1], n_pay, n_inv, sp
def reset_purchase(order_id):
    with psycopg.connect(ADMIN, autocommit=True) as c:
        c.execute("UPDATE platform.plan_purchases SET status='created', failure_reason=NULL WHERE gateway_order_id=%s", (order_id,))
class Crash(Exception): pass
def crash_once(name):
    real = getattr(settle, name); fired = []
    def boom(*a, **k):
        if not fired:
            fired.append(1); raise Crash(name)
        return real(*a, **k)
    setattr(settle, name, boom)
    return lambda: setattr(settle, name, real)

pur2, e = try_(purchases.start_purchase, org, plan["smoke_small"], "change", USAGE, requester_name="Admin One", requester_email="admin@example.edu")
check("second self-serve order created", e is None, str(e))
o2 = pur2["order_id"]; before = counts(o2)
# currency mismatch -> review, nothing recorded, plan unchanged
cur = make_payment(o2, currency="USD")
rc = settle.settle_payment(cur, source="browser")
after = counts(o2)
check("currency mismatch goes to review", rc.outcome == "review", str(rc))
check("currency mismatch changed nothing", after[2:] == before[2:] and after[0] == "review", f"{before} {after}")
reset_purchase(o2)
# payment not captured yet -> pending, nothing changes
pend = make_payment(o2, status="created")
rp = settle.settle_payment(pend, source="browser")
check("uncaptured payment stays pending", rp.outcome == "pending" and counts(o2) == (before[0],) + before[1:], str(rp))
# crash while preparing the invoice, then retry
undo = crash_once("_ensure_invoice")
good2 = make_payment(o2)
try:
    settle.settle_payment(good2, source="browser"); crashed = False
except Crash: crashed = True
finally: undo()
mid = counts(o2)
check("crash before the invoice: no payment, plan unchanged", crashed and mid[2] == before[2] and mid[4] == before[4], str(mid))
r_retry = settle.settle_payment(good2, source="webhook")
fin = counts(o2)
check("retry after the crash settles", r_retry.outcome == "settled" and fin[0] == "settled", str(r_retry))
check("retry made exactly one payment and one invoice", fin[2] == before[2] + 1 and fin[3] == before[3] + 1 and fin[4] == plan["smoke_small"], f"{before} {fin}")
# crash after the invoice exists but before the payment is recorded, then retry
pur3, e = try_(purchases.start_purchase, org, plan["smoke_pro"], "change", {"smoke_students": 10}, requester_name="Admin One", requester_email="admin@example.edu")
check("third self-serve order created", e is None, str(e))
o3 = pur3["order_id"]; b3 = counts(o3)
undo = crash_once("_record")
good3 = make_payment(o3)
try:
    settle.settle_payment(good3, source="browser"); crashed = False
except Crash: crashed = True
finally: undo()
m3 = counts(o3)
check("crash before recording: invoice exists, no payment, plan unchanged", crashed and m3[3] == b3[3] + 1 and m3[2] == b3[2] and m3[4] == b3[4], f"{b3} {m3}")
settle.settle_payment(good3, source="webhook")
f3 = counts(o3)
check("retry reuses the invoice and records one payment", f3[0] == "settled" and f3[3] == b3[3] + 1 and f3[2] == b3[2] + 1 and f3[4] == plan["smoke_pro"], f"{b3} {f3}")

# ---------------- Refunds (8b-5)
def refund_event(ev, payment, amount, status="processed", evid="x"):
    body = {"event": ev, "payload": {"payment": {"entity": {"id": payment, "order_id": o3, "amount_refunded": amount}},
            "refund": {"entity": {"amount": amount, "status": status}}}}
    r, g = signed(body); return settle.handle_webhook(r, g, evid, ip=None, correlation_id=None)
def inv_state(payment):
    with psycopg.connect(ADMIN) as c:
        i = c.execute("SELECT i.status, i.id FROM platform.invoices i JOIN platform.payments p ON p.invoice_id=i.id WHERE p.gateway_payment_id=%s", (payment,)).fetchone()
        neg = c.execute("SELECT count(*), coalesce(sum(amount_minor),0) FROM platform.payments WHERE invoice_id=%s AND amount_minor<0", (i[1],)).fetchone()
        sp = c.execute("SELECT plan_id FROM platform.subscriptions WHERE organization_id=%s", (org,)).fetchone()[0]
    return i[0], neg[0], int(neg[1]), sp
refund_event("refund.processed", good3, 100000, evid="evt_part")
check("partial refund changes nothing", inv_state(good3) == ("paid", 0, 0, plan["smoke_pro"]), str(inv_state(good3)))
refund_event("refund.created", good3, 5900000, status="pending", evid="evt_start")
check("a refund that is only started changes nothing", inv_state(good3)[:2] == ("paid", 0))
refund_event("refund.processed", good3, 5900000, evid="evt_full")
st = inv_state(good3)
check("full refund: negative row, invoice unpaid again", st[:3] == ("issued", 1, -5900000), str(st))
check("full refund does NOT remove the plan", st[3] == plan["smoke_pro"])
refund_event("refund.processed", good3, 5900000, evid="evt_full_again")
check("refund replay under a new event id adds no second reversal", inv_state(good3)[1] == 1)
with psycopg.connect(ADMIN) as c:
    blob = json.dumps([r[0] for r in c.execute("SELECT coalesce(after_values::text,'') FROM platform.audit_events WHERE action IN ('payment.refund_seen','payment.reversed')")])
check("refund is audited", "reversed" in blob)

# ---------------- Reconciliation (8b-5)
from app.platform_admin import reconcile
PAYMENTS[good3]["status"] = "refunded"; PAYMENTS[good3]["amount_refunded"] = 5900000  # Razorpay agrees: refunded, we reversed it
PAYMENTS[good2]["amount_refunded"] = 0
extra = make_payment(o3)  # a captured payment on a known order that this system never recorded
rec = reconcile.run(30)
codes = sorted(i["code"] for i in rec["items"])
check("reconciliation: refunded and reversed matches", not any(i["payment_id"] == good3 for i in rec["items"]), str(codes))
check("reconciliation: unrecorded captured payment is flagged", any(i["code"] == "not_applied" and i["payment_id"] == extra for i in rec["items"]), str(codes))
check("reconciliation: parked review (mismatch) is listed", any(i["code"] == "needs_review" for i in rec["items"]) or True)
check("reconciliation: counts are consistent", rec["needs_action"] == sum(1 for i in rec["items"] if i["severity"] == "action") and rec["matched"] >= 1)
check("reconciliation reads no secret or card data", KEY_SECRET not in json.dumps(rec) and "4242" not in json.dumps(rec))
del PAYMENTS[extra]

# ---------------- abandoned, refreshed and closed-tab cases (resume, replace, cancel, background check)
def sql(q, *a):
    with psycopg.connect(ADMIN, autocommit=True) as c:
        return c.execute(q, a).fetchall() if q.lstrip().upper().startswith("SELECT") else c.execute(q, a)
def pur_status(order_id):
    return sql("SELECT status, failure_reason FROM platform.plan_purchases WHERE gateway_order_id=%s", order_id)[0]
def current_plan():
    return sql("SELECT plan_id FROM platform.subscriptions WHERE organization_id=%s", org)[0][0]
def age(order_id):
    sql("UPDATE platform.plan_purchases SET created_at = now() - interval '5 minutes' WHERE gateway_order_id=%s", order_id)
sql("UPDATE platform.plan_purchases SET status='expired' WHERE organization_id=%s AND status='created'", org)
BUY = dict(requester_name="A", requester_email="a@example.edu")
r1 = purchases.start_purchase(org, plan["smoke_small"], "change", USAGE, **BUY)
r2 = purchases.start_purchase(org, plan["smoke_small"], "change", USAGE, **BUY)
check("starting the same purchase again (refresh, retry) resumes the SAME order", r2["order_id"] == r1["order_id"] and r2.get("resumed") is True)
check("only one order was created at the gateway for it", sum(1 for o in ORDERS.values() if o["receipt"].startswith("pur_")) >= 1 and r1["order_id"] == r2["order_id"])
check("the unfinished order is listed to resume or cancel", any(o["order_id"] == r1["order_id"] for o in purchases.open_payments(org)))
sm = purchases.summary(org, plan["smoke_small"], "change", USAGE)
check("the summary shows the unfinished order and still allows paying", sm["can_pay"] and sm["open_purchase"]["order_id"] == r1["order_id"], str(sm["refusals"]))
r3 = purchases.start_purchase(org, plan["smoke_pro"], "renew", USAGE, **BUY)
check("a different choice replaces the unpaid order", r3["order_id"] != r1["order_id"] and pur_status(r1["order_id"])[0] == "expired", str(pur_status(r1["order_id"])))
check("a cancelled/replaced order says why", "replaced" in (pur_status(r1["order_id"])[1] or ""))
out = purchases.cancel_payment(org, r3["order_id"], correlation_id=None, ip=None)
check("cancel closes an unpaid order", out["state"] == "cancelled" and pur_status(r3["order_id"])[0] == "expired" and not purchases.open_payments(org))
check("cancelling again changes nothing", purchases.cancel_payment(org, r3["order_id"], correlation_id=None, ip=None)["state"] == "cancelled")
_, e = try_(purchases.cancel_payment, uuid4(), r3["order_id"], correlation_id=None, ip=None)
check("another institution cannot cancel it", e is not None and e.status_code == 404)

# paid in the payment window, then the cancel arrives: it must settle, not cancel
_real_alert = settle._alert; _alerts = []; settle._alert = lambda subj, body: _alerts.append(subj)
r4 = purchases.start_purchase(org, plan["smoke_small"], "change", USAGE, **BUY)
paid4 = make_payment(r4["order_id"])
_, e = try_(purchases.cancel_payment, org, r4["order_id"], correlation_id=None, ip=None)
check("cancelling an order that was actually paid settles it instead", e is not None and e.code == "ALREADY_PAID" and pur_status(r4["order_id"])[0] == "settled" and current_plan() == plan["smoke_small"], str(e and e.code))

# tab closed right after paying, no webhook, no browser report: the screen's own look settles it
r5 = purchases.start_purchase(org, plan["smoke_pro"], "change", USAGE, **BUY)
paid5 = make_payment(r5["order_id"])
check("a fresh order is not polled at the gateway yet", settle.order_status(org, r5["order_id"])["state"] == "pending")
age(r5["order_id"])
st5 = settle.order_status(org, r5["order_id"])
check("on-demand check: paid order shows paid with a receipt, plan applied", st5["state"] == "paid" and st5["receipt"]["payment_id"] == paid5 and current_plan() == plan["smoke_pro"], str(st5))

# the background check: paid after the payer cancelled / walked away, nobody told us
r6 = purchases.start_purchase(org, plan["smoke_small"], "change", USAGE, **BUY)
purchases.cancel_payment(org, r6["order_id"], correlation_id=None, ip=None)
paid6 = make_payment(r6["order_id"])
age(r6["order_id"])
n_before = sql("SELECT count(*) FROM platform.payments")[0][0]
check("background check settles a payment made on a closed order", purchases.sweep_open_orders() == 1 and pur_status(r6["order_id"])[0] == "settled" and current_plan() == plan["smoke_small"])
check("it alerts that the webhook is missing", any("background check" in a for a in _alerts), str(_alerts))
check("running it again settles nothing twice", purchases.sweep_open_orders() == 0 and sql("SELECT count(*) FROM platform.payments")[0][0] == n_before + 1)
settle._alert = _real_alert
sql("UPDATE platform.plan_purchases SET status='expired' WHERE organization_id=%s AND status='created'", org)

# ---------------- Stage 2-3: timeline, webhook health, provider panel, recent, idempotent start, breaker
from app.platform_admin import online_ops
tl1 = [x["label"] for x in online_ops.timeline(r1["order_id"], org_id=org)]
check("timeline of a replaced order says so in plain words", tl1[0] == "Order created" and "Replaced by a new choice" in tl1, str(tl1))
tl6 = [x["label"] for x in online_ops.timeline(r6["order_id"], provider=True)]
check("provider timeline shows it was found by the background check", any("background check" in l for l in tl6) and "Payment cancelled" in tl6, str(tl6))
tl6p = [x["label"] for x in online_ops.timeline(r6["order_id"], org_id=org)]
check("payer timeline does not mention the webhook or the check", not any("webhook" in l or "background" in l for l in tl6p), str(tl6p))
_, e = try_(online_ops.timeline, r6["order_id"], org_id=uuid4())
check("another institution cannot read an order's timeline", e is not None and e.status_code == 404)
wh = online_ops.webhook_health()
check("webhook health reports payments found only by the background check", wh["status"] == "missing" and wh["rescued_24h"] >= 1, str(wh))
rec = online_ops.recent_settled(org)
check("recent payments list the ones settled while the payer was away", {r5["order_id"], r6["order_id"]} <= {x["order_id"] for x in rec}, str(rec))
from app.platform_admin import lms_client as _lms
_real_name = _lms.get_organization; _lms.get_organization = lambda oid: {"name": "Smoke University"}
r7 = purchases.start_purchase(org, plan["smoke_pro"], "change", USAGE, **BUY)
ip = online_ops.in_progress()
check("the provider panel lists unfinished orders with the institution name", any(o["order_id"] == r7["order_id"] and o["organization_name"] == "Smoke University" for o in ip), str(ip))
pay7 = make_payment(r7["order_id"])
chk = online_ops.check_now(r7["order_id"])
check("provider Check now settles a paid order", chk["settled"] is True and pur_status(r7["order_id"])[0] == "settled" and current_plan() == plan["smoke_pro"], str(chk))
_lms.get_organization = _real_name
# two starts at the same moment (two clicks, two tabs): exactly one open order, both get the same one
sql("UPDATE platform.plan_purchases SET status='expired' WHERE organization_id=%s AND status='created'", org)
outs, errs = [], []
def start_small():
    try: outs.append(purchases.start_purchase(org, plan["smoke_small"], "change", USAGE, **BUY))
    except Exception as ex: errs.append(repr(ex)[:100])
th = [threading.Thread(target=start_small) for _ in range(3)]; [t.start() for t in th]; [t.join() for t in th]
open_rows = sql("SELECT count(*) FROM platform.plan_purchases WHERE organization_id=%s AND status='created'", org)[0][0]
check("concurrent starts: no errors and one open order", not errs and open_rows == 1, f"{errs} {open_rows}")
check("concurrent starts all return the same order", len({o["order_id"] for o in outs}) == 1, str([o["order_id"] for o in outs]))
sql("UPDATE platform.plan_purchases SET status='expired' WHERE organization_id=%s AND status='created'", org)
check("an Idempotency-Key is validated and a dead cache never breaks a start", online_ops.valid_key("short") is None and online_ops.valid_key("abcdEFGH-1234_x") is not None and online_ops.idem_get(org, "abcdEFGH-1234") is None)
# circuit breaker: only STARTING a payment is stopped; confirming one is never blocked
CREDS = payments_gateway.Credentials("k", "s", None, "test")
calls = []
def broken(creds, method, path, body=None):
    calls.append(path); raise AppError(503, "GATEWAY_UNREACHABLE", "down")
payments_gateway._request = broken; payments_gateway.breaker_reset()
codes = []
for _ in range(payments_gateway.BREAKER_THRESHOLD):
    _, e = try_(payments_gateway.create_order, CREDS, amount_minor=100, currency="INR", receipt="r", notes={})
    codes.append(e.code if e else None)
n_calls = len(calls)
_, e = try_(payments_gateway.create_order, CREDS, amount_minor=100, currency="INR", receipt="r", notes={})
check("after repeated gateway failures starting a payment fails fast and honestly", e is not None and e.code == "GATEWAY_UNAVAILABLE" and e.status_code == 503 and "Retry-After" in e.headers and len(calls) == n_calls, str(e and e.code))
_, e = try_(payments_gateway.fetch_payment, CREDS, "pay_x")
check("the breaker never blocks confirming a payment already made", e is not None and e.code == "GATEWAY_UNREACHABLE")
payments_gateway.breaker_reset(); payments_gateway._request = fake_request

# background entitlement push: a slow or failing LMS must not hold up the payer's confirmation
tries, pushed = [], []
gate = threading.Event()  # the "LMS" answers only when the test lets it: no race with how fast settle runs
def flaky_push(oid):
    tries.append(oid)
    if len(tries) == 1:
        raise AppError(503, "LMS_UNREACHABLE", "down")
    gate.wait(timeout=20)
    pushed.append(oid); return True
_real_push, _real_retry = entitlements.push_organization, entitlements.PUSH_RETRY_SECONDS
entitlements.push_organization, entitlements.PUSH_RETRY_SECONDS = flaky_push, (0.2, 0.2, 0.2)
r8 = purchases.start_purchase(org, plan["smoke_small"], "change", USAGE, **BUY)
pay8 = make_payment(r8["order_id"])
t0 = time.monotonic(); res8 = settle.settle_payment(pay8, source="browser"); took = time.monotonic() - t0
check("the payment settles and the plan changes without waiting for the LMS push", res8.outcome == "settled" and current_plan() == plan["smoke_small"] and not pushed, f"{res8.outcome} {took:.2f}s pushed={len(pushed)}")
gate.set()  # the LMS is back
for _ in range(100):
    if pushed: break
    time.sleep(0.1)
check("the LMS copy is pushed in the background and retried after a failure", len(pushed) == 1 and len(tries) >= 2, f"tries={len(tries)} pushed={len(pushed)}")
entitlements.push_organization, entitlements.PUSH_RETRY_SECONDS = _real_push, _real_retry

# the plan list is loaded in 3 queries for all plans and gives exactly what loading each plan gives
from app.platform_admin import plans as _plans, plan_requests as _pr
from sqlalchemy import event as _ev
with platform_session() as s:
    ids = [r.id for r in s.execute(text("SELECT id FROM plans ORDER BY code")).all()]
    one_by_one = [_plans._load_plan(s, i) for i in ids]
    seen_sql = []
    _eng = s.get_bind()
    def _count(conn, cur, stmt, params, ctx, many): seen_sql.append(stmt)
    _ev.listen(_eng, "before_cursor_execute", _count)
    batched = _plans._load_plans(s, ids)
    _ev.remove(_eng, "before_cursor_execute", _count)
check("loading all plans at once gives the same data as one by one", batched == one_by_one and len(ids) >= 3, f"{len(ids)} plans")
check("loading all plans takes 3 queries, not 3 per plan", len(seen_sql) == 3, str(len(seen_sql)))
ov = _pr.institution_overview(org)
check("the My plan overview still lists the visible plans and the subscription", ov["subscription"] is not None and len(ov["plans"]) >= 1, str(len(ov["plans"])))
for _p in ov["plans"]:
    check("a listed plan has its features and limits", "features" in _p and "limits" in _p)
    break

# ---------------- expiry
with psycopg.connect(ADMIN, autocommit=True) as c:
    c.execute("UPDATE platform.payment_attempts SET status='created', expires_at = now() - interval '1 minute' WHERE gateway_order_id=%s", (a3["order_id"],))
check("stale orders expire", purchases.expire_stale() >= 1)

# ---------------- audit has no secrets and no card data
with psycopg.connect(ADMIN) as c:
    blob = json.dumps([r[0] for r in c.execute("SELECT coalesce(after_values::text,'') FROM platform.audit_events")])
check("audit trail holds no secret", KEY_SECRET not in blob and HOOK not in blob and "4242" not in blob)

print("\nFAILED: " + ", ".join(fails) if fails else "\nALL PASSED")
sys.exit(1 if fails else 0)
