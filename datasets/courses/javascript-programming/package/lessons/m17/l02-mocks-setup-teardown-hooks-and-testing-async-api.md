## Learning objectives

By the end of this lesson you will be able to:

- isolate units under test using Node's built-in `t.mock.fn()` spies and dependency injection,
- share clean per-test setup and cleanup with `beforeEach` and `afterEach` (or `t.after(...)`),
- write deterministic integration tests against ephemeral `node:http` servers on port `0`.

## Testing collaborators with `t.mock`

When testing a function that sends emails or reads the clock, replace the real collaborator with a mock/spy using `t.mock.fn(...)`. You can inspect `spy.mock.callCount()` and `spy.mock.calls[0].arguments` to verify exact interactions without hitting external networks!

## Lifecycle hooks and test isolation

Tests must never depend on the order they run in or share mutated state! Reset test databases/maps inside `beforeEach` and close servers or temp directories inside `after` / `t.after(...)` so every test starts from a known clean slate.

## Real-world application and common mistakes

CI pipelines run unit + HTTP integration test suites (`node --test`) on every pull request in under a second. Using `t.mock.fn()` and injected dependencies lets you test error branches (such as simulated mailer outages or database timeouts) without external network flakiness. Never hardcode port `3000` in integration tests — always bind port `0` (`server.listen(0, "127.0.0.1")`) so parallel test files never collide with `EADDRINUSE`, and always close servers inside `t.after(...)` so Node doesn't hang waiting for open sockets after tests finish. Keep mock implementations minimal and strictly focused on the collaborator contract under test rather than re-implementing production logic inside the mock. Always verify both positive expectations and error/rejection branches so code coverage includes failure paths.

#### Example: Mocking callbacks and testing async rejections with node:test

```js
const test = require("node:test");
const assert = require("node:assert/strict");

async function notifyOrder(order, mailer) {
  if (order.total <= 0) throw new Error("empty order");
  await mailer.send(order.email, `Confirmed #${order.id}`);
  return { notified: true };
}

test("notifyOrder calls mailer with expected args", async (t) => {
  const send = t.mock.fn(async () => {});
  const res = await notifyOrder({ id: 9, email: "a@b.test", total: 40 }, { send });
  assert.deepEqual(res, { notified: true });
  assert.equal(send.mock.callCount(), 1);
  assert.deepEqual(send.mock.calls[0].arguments, ["a@b.test", "Confirmed #9"]);
});

test("notifyOrder rejects on zero total", async () => {
  const send = async () => {};
  await assert.rejects(() => notifyOrder({ id: 1, total: 0 }, { send }), /empty order/);
});
```

Expected output:

```text
ok 1 - notifyOrder calls mailer with expected args
ok 2 - notifyOrder rejects on zero total
# tests 2
# pass 2
# fail 0
```

- `t.mock.fn(...)` records call counts and arguments with zero third-party mocking libraries.
