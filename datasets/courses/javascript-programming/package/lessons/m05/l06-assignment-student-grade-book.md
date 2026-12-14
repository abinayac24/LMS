## Learning objectives

- use declarative array pipelines (`map`, `filter`, `reduce`, `flatMap`, `every`, `some`) to analyse tabular data,
- sort without mutating input arrays using ES2023 `toSorted`,
- format ranking and statistical summaries accurately.

## Design notes and edge cases

Keep the original `students` array untouched by avoiding in-place `.sort()` directly on `students` or derived arrays you still need in original order. When using `reduce` to find the maximum element, ensure the array is non-empty (or supply an explicit initial accumulator) so an empty cohort would not throw a `TypeError`.

## Assignment: Student grade book

Analyse a grade book stored as an array of students, each with an array of marks, using array methods.

### Requirements

1. Data: Asha [88, 92, 79], Bilal [65, 70, 58], Chen [95, 98, 100], Dana [45, 52, 61], Emil [72, 68, 80].
2. Compute each student's average (one decimal) with `map` and `reduce` without changing the input.
3. Print a ranking sorted by average descending, with position, name and average.
4. Print the class average, the names of students below 60 average, and whether every student has at least one mark >= 60 (`every` + `some`).
5. Print the best single mark in the class and who got it.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct averages without mutating input | 25 |
| Correct ranking | 20 |
| Correct class statistics with filter/every/some | 25 |
| Best single mark found correctly | 15 |
| Readable pipeline code | 15 |

### Hints

- `flatMap` can turn every student into `{ name, mark }` pairs to find the best mark.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Grade book reference solution

```js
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
```

Expected output:

```text
1. Chen   97.7
2. Asha   86.3
3. Emil   73.3
4. Bilal  64.3
5. Dana   52.7
Class average: 74.9
Below 60: Dana
Everyone has a mark >= 60: true
Best mark: 100 by Chen
```

- Averages: Chen 293/3 = 97.67, Asha 259/3 = 86.33, Emil 220/3 = 73.33, Bilal 193/3 = 64.33, Dana 158/3 = 52.67.
- The class average of the rounded averages is 374.3 / 5 = 74.86, shown as 74.9.
- `reduce` without an initial value is safe here because the array is known to be non-empty.
