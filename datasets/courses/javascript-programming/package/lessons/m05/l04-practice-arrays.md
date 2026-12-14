## Learning objectives

- practise array creation, searching, transforming and sorting,
- read and fix array bugs.

## Exercise 1 (beginner): Shopping list

Start with `["milk", "eggs"]`. Add `"bread"` at the end and `"coffee"` at the start, remove `"eggs"` by finding its
index, and print the list numbered from 1.

## Exercise 2 (intermediate): Exam statistics

Given scores `[78, 92, 64, 88, 92, 55, 71]`, print the average (one decimal), the highest and lowest, how many passed
(>= 60), the scores sorted descending and the distinct scores.

## Exercise 3 (intermediate): Word frequency

Count how often each word appears in `"the cat and the hat and the bat"` and print the words sorted by frequency
(descending) and then alphabetically.

## Exercise 4 (debugging)

```js
const marks = [40, 100, 9, 75];
const top = marks.sort()[marks.length - 1];
const doubled = marks.map((m) => { m * 2 });
console.log(top, doubled);
```

It prints `9 [ undefined, undefined, undefined, undefined ]`. Bugs: `sort()` sorts as strings (and mutates `marks`), and
the `map` callback has braces without `return`. Use `Math.max(...marks)` (or a numeric comparator on a copy) and
`(m) => m * 2`.

## Exercise 5 (advanced): Real-world scenario, inventory restock

An inventory is an array of `{ sku, name, qty, min }`. Produce a restock list: items whose `qty < min`, with the
amount to order (`min * 2 - qty`), sorted by amount descending, and the total units to order.

#### Example: Solution 1: shopping list

```js
const list = ["milk", "eggs"];
list.push("bread");
list.unshift("coffee");
const i = list.indexOf("eggs");
if (i !== -1) {
  list.splice(i, 1);
}
list.forEach((item, index) => console.log(`${index + 1}. ${item}`));
```

Expected output:

```text
1. coffee
2. milk
3. bread
```

- Always check `indexOf` for `-1` before `splice`: `splice(-1, 1)` would remove the LAST element.

#### Example: Solution 2: exam statistics

```js
const scores = [78, 92, 64, 88, 92, 55, 71];
const avg = scores.reduce((s, v) => s + v, 0) / scores.length;
console.log("average:", avg.toFixed(1));
console.log("max:", Math.max(...scores), "min:", Math.min(...scores));
console.log("passed:", scores.filter((s) => s >= 60).length);
console.log("sorted:", scores.toSorted((a, b) => b - a).join(" "));
console.log("distinct:", [...new Set(scores)].join(" "));
```

Expected output:

```text
average: 77.1
max: 92 min: 55
passed: 6
sorted: 92 92 88 78 71 64 55
distinct: 78 92 64 88 55 71
```

- 540 / 7 = 77.142..., shown as 77.1.
- `Math.max(...scores)` spreads the array into separate arguments.
- A `Set` keeps one copy of each value in insertion order (module 8); spreading it back gives an array.

#### Example: Solution 3: word frequency

```js
const text = "the cat and the hat and the bat";
const counts = text.split(" ").reduce((acc, w) => {
  acc[w] = (acc[w] ?? 0) + 1;
  return acc;
}, {});
const ranked = Object.entries(counts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
for (const [word, n] of ranked) {
  console.log(word, n);
}
```

Expected output:

```text
the 3
and 2
bat 1
cat 1
hat 1
```

- `Object.entries` turns the counts object into `[word, count]` pairs (module 6) that can be sorted.
- Ties on count are broken alphabetically by `||`.

#### Example: Solution 4: fixed marks

```js
const marks = [40, 100, 9, 75];
const top = Math.max(...marks);
const doubled = marks.map((m) => m * 2);
console.log(top, doubled);
```

Expected output:

```text
100 [ 80, 200, 18, 150 ]
```

- No sorting is needed to find a maximum; the original order is preserved.

#### Example: Solution 5: restock list

```js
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
```

Expected output:

```text
A1 Pens     order 35
D4 Tape     order 11
C3 Stapler  order 7
Total units: 53
```

- Filter, map to a smaller result object, sort, then summarise: a typical reporting pipeline.
