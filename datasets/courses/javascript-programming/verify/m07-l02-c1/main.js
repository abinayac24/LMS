const text = "Order #A12 shipped on 2026-03-14, order #B7 on 2026-04-02.";

console.log(/order/.test(text), /order/i.test("ORDER"), /^\d{4}$/.test("2026"), /^\d{4}$/.test("x2026"));

const first = text.match(/#([A-Z])(\d+)/);
console.log(first[0], first[1], first[2], first.index);

console.log(text.match(/\d{4}-\d{2}-\d{2}/g));

for (const m of text.matchAll(/(?<year>\d{4})-(?<month>\d{2})-(?<day>\d{2})/g)) {
  const { year, month, day } = m.groups;
  console.log(`${day}/${month}/${year}`);
}
console.log("no digits".match(/\d+/));
console.log("1.5 125".match(/1.5/g), "1.5 125".match(/1\.5/g));
