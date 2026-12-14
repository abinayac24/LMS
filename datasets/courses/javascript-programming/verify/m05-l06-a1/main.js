const students = [
  { name: "Asha", marks: [88, 92, 79] },
  { name: "Bilal", marks: [65, 70, 58] },
  { name: "Chen", marks: [95, 98, 100] },
  { name: "Dana", marks: [45, 52, 61] },
  { name: "Emil", marks: [72, 68, 80] },
];
const average = (values) => values.reduce((s, v) => s + v, 0) / values.length;

const report = students.map((s) => ({ name: s.name, avg: Math.round(average(s.marks) * 10) / 10 }));
const ranking = report.toSorted((a, b) => b.avg - a.avg);
ranking.forEach((r, i) => console.log(`${i + 1}. ${r.name.padEnd(6)} ${r.avg.toFixed(1)}`));

const classAvg = average(report.map((r) => r.avg));
console.log(`Class average: ${classAvg.toFixed(1)}`);
const below = report.filter((r) => r.avg < 60).map((r) => r.name);
console.log(`Below 60: ${below.join(", ") || "none"}`);
const allHaveSixty = students.every((s) => s.marks.some((m) => m >= 60));
console.log(`Everyone has a mark >= 60: ${allHaveSixty}`);

const best = students
  .flatMap((s) => s.marks.map((mark) => ({ name: s.name, mark })))
  .reduce((top, cur) => (cur.mark > top.mark ? cur : top));
console.log(`Best mark: ${best.mark} by ${best.name}`);
