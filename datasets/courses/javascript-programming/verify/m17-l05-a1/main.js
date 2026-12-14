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
