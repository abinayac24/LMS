"""Real-Redis check of the LMS payment limiter, sharing state with the console's. Run by run.sh."""
import asyncio, hashlib, os, sys
import redis.asyncio as aioredis
from app.modules.plan import payment_limits

print("SCRIPT_SHA " + hashlib.sha256(payment_limits.WINDOW_SCRIPT.encode()).hexdigest())

async def main() -> int:
    fails = []
    def check(name, cond, extra=""):
        print(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if (extra and not cond) else ""))
        if not cond: fails.append(name)
    r = aioredis.Redis.from_url(os.environ["SMOKE_REDIS_URL"])
    tag = open("/shared/tag").read().strip()
    count, ttl = await payment_limits.hit(r, f"rl:shared:{tag}", 3600)
    check("one key, two apps: the LMS sees the console's 3 hits and adds its own", count == 4 and 1 <= ttl <= 3600, f"{count} {ttl}")
    key = f"rl:lms:{tag}"
    counts = [(await payment_limits.hit(r, key, 60))[0] for _ in range(5)]
    check("counts rise by one per hit", counts == [1, 2, 3, 4, 5], str(counts))
    await r.aclose()
    print("\nFAILED: " + ", ".join(fails) if fails else "\nALL PASSED (LMS side)")
    return 1 if fails else 0

sys.exit(asyncio.run(main()))
