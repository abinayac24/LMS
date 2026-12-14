const order = {
  id: 1001,
  customer: "Ana",
  items: [{ sku: "A1", qty: 2 }, { sku: "B7", qty: 1 }],
  paid: true,
  note: undefined,
  total: NaN,
  createdAt: new Date(Date.UTC(2026, 0, 15, 9, 30)),
  format() { return "order"; },
};
console.log(JSON.stringify(order));
console.log(JSON.stringify({ id: order.id, items: order.items }, null, 2));
console.log(JSON.stringify(order, ["id", "customer"]));
console.log(JSON.stringify(order, (key, value) => (key === "customer" ? value.toUpperCase() : value), 0).slice(0, 27));
console.log(JSON.stringify([1, undefined, () => 1]));
console.log(JSON.stringify(new Map([["a", 1]])), JSON.stringify(Object.fromEntries(new Map([["a", 1]]))));
