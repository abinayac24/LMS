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
