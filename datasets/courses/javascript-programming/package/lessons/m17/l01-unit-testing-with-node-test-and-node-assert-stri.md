## Learning objectives

By the end of this lesson you will be able to:

- organize automated unit tests using Node's built-in `node:test` (`describe`, `it`, `test`) with zero external dependencies,
- write precise assertions with `node:assert/strict` (`equal`, `deepEqual`, `throws`, `rejects`),
- test both synchronous pure functions and asynchronous / rejecting Promises cleanly.

## Zero-dependency testing in Node.js

Modern Node.js ships an official built-in test runner (`node:test`) and strict assertion library (`node:assert/strict`). Prefer `node:assert/strict` over legacy `node:assert` because `strict.equal` uses `Object.is` (`===`-like strict equality) and `strict.deepEqual` checks deep structural equality without loose `==` coercion!

Key assertions:
- `assert.equal(actual, expected)` — primitive strict comparison
- `assert.deepEqual(actual, expected)` — deep array/object equality
- `assert.throws(() => fn(), /expected message/)` — synchronous error verification
- `await assert.rejects(() => asyncFn(), { name: "RangeError" })` — asynchronous rejection verification

## Real-world application and common mistakes

Automated unit tests act as living specifications and safety nets during refactoring — when `node --test` runs in milliseconds, developers catch regressions immediately before pushing code.

- Forgetting `await` on `assert.rejects(...)` — without `await`, the test finishes before the rejection check runs and passes falsely!
- Using `assert.equal([1, 2], [1, 2])` on arrays/objects — `equal` checks reference identity; use `assert.deepEqual` for structural equality.
- Leaving `console.log` debug noise or testing private implementation details instead of public inputs, outputs, and thrown errors.
- Writing fragile assertions that check whole formatted error strings instead of testing error classes or stable message fragments with regexes.
- Skipping boundary tests (`0`, empty arrays, negative counts) where off-by-one and validation bugs hide most frequently.
- Comparing floating-point numbers with exact `assert.equal` instead of rounding to integer cents or checking tolerances explicitly.

#### Example: Unit tests with node:test and node:assert/strict

```js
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
```

Expected output:

```text
    ok 1 - splits evenly when divisible
    ok 2 - distributes remainder cents to first shares
    ok 3 - throws RangeError on zero people
# tests 3
# pass 3
# fail 0
```

- `node:test` runs each `test(...)` and prints TAP/test summary lines to stdout.
