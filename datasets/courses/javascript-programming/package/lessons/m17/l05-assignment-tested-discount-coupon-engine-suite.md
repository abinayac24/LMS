## Learning objectives

- design a clean pricing/coupon engine and write a comprehensive `node:test` suite testing every rule, boundary, and error path,
- use `t.mock.fn` to verify audit logging and clock injection for expiration checks,
- achieve 100% deterministic passing assertions under `node:test`.

## Design notes and edge cases

Implement `applyCheckout(cart, { coupon, nowMs, logger })` supporting percentage coupons (`"SAVE10"`, `"SAVE20"`), minimum spend rules, expired coupon rejection, and integer-cent rounding. Write a full `node:test` suite verifying normal checkout, expired coupon `RangeError` via `assert.throws`, empty cart handling, and mocked `logger` invocation count/payloads so every business rule is covered automatically without manual console checks. Test boundary values such as a coupon applied at the exact `minCents` threshold (`total === minCents`) and at `nowMs === expiresAt`.

## Assignment: Tested checkout & coupon suite

Build `applyCheckout` and a thorough `node:test` + `node:assert/strict` suite covering valid discounts, expired coupons, boundary totals, and mock logger verification.

### Requirements

1. Calculate subtotal in integer cents (`qty * unitCents`) and reject invalid negative quantities/prices.
2. Support coupon registry with expiration timestamps compared against an injected `nowMs` clock.
3. Throw typed/informative errors on expired or unknown coupons, and verify them with `assert.throws`.
4. Invoke optional `logger({ subtotalCents, discountCents, totalCents })` and verify calls with `t.mock.fn`.
5. Include at least 5 distinct `test(...)` cases covering normal, boundary, error, and mock behaviors.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Integer-cent checkout calculations | 25 |
| Coupon expiration & validation errors | 25 |
| Five+ comprehensive node:test cases | 25 |
| Mock logger verification with t.mock.fn | 15 |
| All tests passing cleanly | 10 |

### Hints

- Keep `COUPONS` immutable and pass `nowMs = Date.now()` as a default parameter so tests can inject deterministic timestamps.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Tested checkout suite reference solution

```js
const test = require("node:test");
const assert = require("node:assert/strict");

const COUPONS = {
  SAVE10: { pct: 10, minCents: 1000, expiresAt: 2000000 },
  VIP25: { pct: 25, minCents: 5000, expiresAt: 2000000 },
};

function applyCheckout(items, { coupon = null, nowMs = 1000000, logger = null } = {}) {
  if (!Array.isArray(items) || items.length === 0) throw new Error("cart is empty");
  let subtotalCents = 0;
  for (const it of items) {
    if (!Number.isInteger(it.qty) || it.qty <= 0 || !Number.isInteger(it.unitCents) || it.unitCents < 0) {
      throw new RangeError("invalid line item");
    }
    subtotalCents += it.qty * it.unitCents;
  }

  let discountCents = 0;
  if (coupon) {
    const rule = COUPONS[coupon];
    if (!rule) throw new Error(`unknown coupon: ${coupon}`);
    if (nowMs > rule.expiresAt) throw new Error(`coupon expired: ${coupon}`);
    if (subtotalCents < rule.minCents) throw new Error(`minimum spend not met for ${coupon}`);
    discountCents = Math.round((subtotalCents * rule.pct) / 100);
  }

  const result = { subtotalCents, discountCents, totalCents: subtotalCents - discountCents };
  if (logger) logger(result);
  return result;
}

test.describe("applyCheckout", () => {
  test("computes subtotal without coupon", () => {
    const out = applyCheckout([{ qty: 2, unitCents: 750 }]);
    assert.deepEqual(out, { subtotalCents: 1500, discountCents: 0, totalCents: 1500 });
  });

  test("applies valid percentage coupon", () => {
    const out = applyCheckout([{ qty: 1, unitCents: 2000 }], { coupon: "SAVE10", nowMs: 1500000 });
    assert.deepEqual(out, { subtotalCents: 2000, discountCents: 200, totalCents: 1800 });
  });

  test("rejects expired coupon and minimum spend shortfall", () => {
    assert.throws(() => applyCheckout([{ qty: 1, unitCents: 2000 }], { coupon: "SAVE10", nowMs: 3000000 }), /expired/);
    assert.throws(() => applyCheckout([{ qty: 1, unitCents: 500 }], { coupon: "SAVE10", nowMs: 1000 }), /minimum spend/);
  });

  test("rejects empty cart and invalid item qty", () => {
    assert.throws(() => applyCheckout([]), /empty/);
    assert.throws(() => applyCheckout([{ qty: -1, unitCents: 100 }]), RangeError);
  });

  test("invokes injected logger once with final totals", (t) => {
    const log = t.mock.fn();
    applyCheckout([{ qty: 2, unitCents: 3000 }], { coupon: "VIP25", nowMs: 1000, logger: log });
    assert.equal(log.mock.callCount(), 1);
    assert.deepEqual(log.mock.calls[0].arguments[0], { subtotalCents: 6000, discountCents: 1500, totalCents: 4500 });
  });
});
```

Expected output:

```text
    ok 1 - computes subtotal without coupon
    ok 2 - applies valid percentage coupon
    ok 3 - rejects expired coupon and minimum spend shortfall
    ok 4 - rejects empty cart and invalid item qty
    ok 5 - invokes injected logger once with final totals
# tests 5
# pass 5
# fail 0
```

- All 5 tests verify integer-cent precision, coupon expiration, minimum spend, validation, and mock call inspection.
