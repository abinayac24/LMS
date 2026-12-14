const test = require("node:test");
const assert = require("node:assert/strict");

function splitTotal(cents, people) {
  if (!Number.isInteger(people) || people <= 0) throw new RangeError("people must be > 0");
  const base = Math.floor(cents / people);
  const rem = cents % people;
  return Array.from({ length: people }, (_, i) => base + (i < rem ? 1 : 0));
}

test.describe("splitTotal", () => {
  test("splits evenly when divisible", () => {
    assert.deepEqual(splitTotal(1000, 4), [250, 250, 250, 250]);
  });

  test("distributes remainder cents to first shares", () => {
    assert.deepEqual(splitTotal(100, 3), [34, 33, 33]);
  });

  test("throws RangeError on zero people", () => {
    assert.throws(() => splitTotal(100, 0), RangeError);
  });
});
