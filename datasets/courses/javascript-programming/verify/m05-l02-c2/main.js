const orders = [
  { id: 1, customer: "Ana", amount: 120, status: "paid" },
  { id: 2, customer: "Ben", amount: 35, status: "pending" },
  { id: 3, customer: "Ana", amount: 60, status: "paid" },
  { id: 4, customer: "Cy", amount: 220, status: "paid" },
  { id: 5, customer: "Ben", amount: 15, status: "cancelled" },
];

const paid = orders.filter((o) => o.status === "paid");
const revenue = paid.map((o) => o.amount).reduce((sum, a) => sum + a, 0);
console.log(`Paid orders: ${paid.length}, revenue: ${revenue}`);

const byCustomer = paid.reduce((acc, o) => {
  acc[o.customer] = (acc[o.customer] ?? 0) + o.amount;
  return acc;
}, {});
console.log(byCustomer);

const countByStatus = orders.reduce((acc, o) => {
  acc[o.status] = (acc[o.status] ?? 0) + 1;
  return acc;
}, {});
console.log(countByStatus);

const big = orders
  .filter((o) => o.amount >= 60)
  .map((o) => `#${o.id} ${o.customer}`)
  .join(", ");
console.log(big);
