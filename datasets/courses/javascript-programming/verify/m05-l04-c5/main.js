const inventory = [
  { sku: "A1", name: "Pens", qty: 5, min: 20 },
  { sku: "B2", name: "Paper", qty: 50, min: 30 },
  { sku: "C3", name: "Stapler", qty: 1, min: 4 },
  { sku: "D4", name: "Tape", qty: 9, min: 10 },
];
const restock = inventory
  .filter((item) => item.qty < item.min)
  .map((item) => ({ sku: item.sku, name: item.name, order: item.min * 2 - item.qty }))
  .toSorted((a, b) => b.order - a.order);
for (const r of restock) {
  console.log(`${r.sku} ${r.name.padEnd(8)} order ${r.order}`);
}
console.log("Total units:", restock.reduce((s, r) => s + r.order, 0));
