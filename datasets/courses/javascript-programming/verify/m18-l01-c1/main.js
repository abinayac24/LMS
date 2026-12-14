// 1. Closure counter
function makeCounter(step = 1) {
  let n = 0;
  return () => (n += step);
}
const c = makeCounter(5);
console.log("Counter:", c(), c());

// 2. Non-mutating update & Map grouping
const orders = [
  { id: 1, status: "paid", total: 40 },
  { id: 2, status: "pending", total: 25 },
  { id: 3, status: "paid", total: 60 },
];
const paidTotal = orders.filter((o) => o.status === "paid").reduce((s, o) => s + o.total, 0);
console.log("Paid total:", paidTotal);

// 3. Microtask vs macrotask
setTimeout(() => console.log("Order: macrotask"), 0);
Promise.resolve().then(() => console.log("Order: microtask"));
console.log("Order: sync");
