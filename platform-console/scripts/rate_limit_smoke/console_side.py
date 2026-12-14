"""Real-Redis checks of the console's limiter and payment guard. Run by run.sh against a THROWAWAY Redis."""
import hashlib, os, sys, uuid
import redis
from app.core import rate_limit
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.platform_admin import payment_guard, settle

fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if (extra and not cond) else ""))
    if not cond: fails.append(name)

r = redis.Redis.from_url(os.environ["AGNOHIRE_REDIS_URL"], decode_responses=True)
r.flushdb()
tag = uuid.uuid4().hex[:8]
print("SCRIPT_SHA " + hashlib.sha256(rate_limit._WINDOW.encode()).hexdigest())

# --- the sliding window on a real Redis
key = f"rl:smoke:{tag}"
for _ in range(5): rate_limit.enforce(key, limit=5, fail_closed=True)
try:
    rate_limit.enforce(key, limit=5, fail_closed=True); err = None
except AppError as e: err = e
check("6th hit in a window is refused with 429", err is not None and err.status_code == 429)
check("refusal carries Retry-After and RateLimit headers", err is not None and int(err.headers["Retry-After"]) >= 1 and err.headers["RateLimit-Limit"] == "5")
ttl_keys = [k for k in r.scan_iter(match=f"{key}:*")]
check("counters expire on their own", ttl_keys and all(r.ttl(k) > 0 for k in ttl_keys), str(ttl_keys))
# state shared with the LMS limiter (a long window so the two runs cannot straddle a boundary)
for _ in range(3): rate_limit.hit(f"rl:shared:{tag}", 3600)
open("/shared/tag", "w").write(tag)

# --- the payment guard on a real Redis (audit and alert replaced: no database or mail here)
settle._audit = lambda *a, **k: None
alerts = []; settle._alert = lambda *a, **k: alerts.append(a)
org = uuid.uuid4(); other = uuid.uuid4()
n = get_settings().payment_failure_threshold
for i in range(n - 1): payment_guard.record_failure(org, dedupe_id=f"pay_{tag}_{i}")
try: payment_guard.assert_not_paused(org); ok = True
except AppError: ok = False
check("below the threshold nothing is paused", ok)
payment_guard.record_failure(org, dedupe_id=f"pay_{tag}_dup"); payment_guard.record_failure(org, dedupe_id=f"pay_{tag}_dup")
try: payment_guard.assert_not_paused(org); e = None
except AppError as ex: e = ex
check("reaching the threshold pauses starts (a failure seen twice counts once)", e is not None and e.code == "PAYMENTS_PAUSED" and e.status_code == 429)
check("the pause expires by itself (has a TTL)", 0 < r.ttl(f"rl:payhold:{org}") <= get_settings().payment_hold_seconds)
check("one alert for one pause", len(alerts) == 1, str(len(alerts)))
try: payment_guard.assert_not_paused(other); ok = True
except AppError: ok = False
check("another institution is not paused", ok)
check("the pause is listed", [h["organization_id"] for h in payment_guard.list_holds()] == [str(org)])
check("a Super Admin can lift it", payment_guard.clear(org) is True and payment_guard.seconds_paused(org) == 0)
check("no failure count is left after clearing", not list(r.scan_iter(match=f"rl:payfail:{org}:*")))

# --- Redis unreachable: fail-open callers still get a (per-process) limit; fail-closed ones refuse
good = rate_limit.get_redis
dead = redis.Redis(host="127.0.0.1", port=1, socket_connect_timeout=0.3, socket_timeout=0.3)
rate_limit.get_redis = lambda: dead
k2 = f"rl:down:{tag}"
for _ in range(3): rate_limit.enforce(k2, limit=3, fail_closed=False)
try: rate_limit.enforce(k2, limit=3, fail_closed=False); e = None
except AppError as ex: e = ex
check("Redis down: a fail-open limit still holds (per process)", e is not None and e.status_code == 429)
try: rate_limit.enforce(k2 + "x", limit=3, fail_closed=True); e = None
except AppError as ex: e = ex
check("Redis down: a fail-closed limit refuses with 503", e is not None and e.status_code == 503)
rate_limit.get_redis = good
payment_guard.get_redis = lambda: dead
try: payment_guard.assert_not_paused(org); ok = True
except AppError: ok = False
payment_guard.record_failure(org, dedupe_id="pay_x")  # must not raise
check("Redis down: the payment guard never blocks a payment", ok)

print("\nFAILED: " + ", ".join(fails) if fails else "\nALL PASSED (console side)")
sys.exit(1 if fails else 0)
