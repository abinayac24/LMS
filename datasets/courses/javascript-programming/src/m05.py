from h import C, L, Q, S, M, links

L1 = L("Array Basics: Creating, Reading and Changing Arrays", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- create arrays and read elements by index,
- add and remove elements at both ends and in the middle,
- search arrays with `indexOf`, `includes`, `find` and `findIndex`,
- distinguish methods that mutate an array from methods that return a new one.

## Creating arrays

An **array** is an ordered list of values. Elements can have any type, even mixed, but in practice an array usually
holds values of one kind.

```js
const empty = [];
const primes = [2, 3, 5, 7];
const matrix = [[1, 2], [3, 4]];          // arrays can contain arrays
const filled = Array(3).fill(0);           // [0, 0, 0]
const range = Array.from({ length: 5 }, (_, i) => i * 10); // [0, 10, 20, 30, 40]
```

## Indexes and length

- Indexes start at 0; the last element is at `length - 1`.
- Reading an index that does not exist gives `undefined` (no error).
- `arr.at(-1)` reads from the end: `-1` is the last element.
- `length` is one more than the highest index. Setting `arr.length = 0` empties an array.

## Adding and removing

| Method | Effect | Returns | Mutates? |
|---|---|---|---|
| `push(x)` | add at end | new length | yes |
| `pop()` | remove last | removed element | yes |
| `unshift(x)` | add at start | new length | yes |
| `shift()` | remove first | removed element | yes |
| `splice(start, deleteCount, ...items)` | remove/insert anywhere | array of removed | yes |
| `slice(start, end)` | copy a part (end excluded) | new array | no |
| `concat(other)` | join arrays | new array | no |
| `toSpliced`, `toSorted`, `toReversed`, `with(i, v)` | non-mutating versions (ES2023) | new array | no |

The difference between mutating and non-mutating methods matters when several parts of a program share the same
array: mutation changes it for everyone.

## Searching

- `indexOf(x)` returns the first index of `x` or `-1`.
- `includes(x)` returns `true`/`false` (and, unlike `indexOf`, finds `NaN`).
- `find(fn)` returns the first element for which the callback returns truthy, or `undefined`.
- `findIndex(fn)` returns its index or `-1`. `findLast` and `findLastIndex` search from the end.

`indexOf` and `includes` compare with `===`, so they cannot find an object by its contents; use `find` with a
callback for that.

## Copying arrays

`const copy = [...original]` or `original.slice()` makes a **shallow** copy: a new array whose elements are the same
values. If the elements are objects, both arrays share those objects. `structuredClone(value)` makes a deep copy.

## Arrays are objects

`typeof []` is `"object"`. Use `Array.isArray(x)` to check for an array. Comparing two arrays with `===` compares
identity, not contents: `[1] === [1]` is `false`.

## Common mistakes

- **Reading `arr[arr.length]`**: one past the end is `undefined`.
- **Confusing `slice` and `splice`**: `slice` copies, `splice` cuts.
- **Expecting `[1, 2] === [1, 2]` to be true.**
- **Thinking `const` arrays cannot change**: `push` still works.
""", code=[
    C("Creating, reading and changing arrays", r"""
const colors = ["red", "green", "blue"];
console.log(colors[0], colors[2], colors[5], colors.at(-1), colors.length);

colors.push("yellow");
colors.unshift("black");
console.log(colors);

const last = colors.pop();
const first = colors.shift();
console.log(first, last, colors);

const removed = colors.splice(1, 1, "lime", "teal");
console.log(removed, colors);

const part = colors.slice(1, 3);
console.log(part, colors.length);

const range = Array.from({ length: 5 }, (_, i) => i * 10);
console.log(range, Array(3).fill(0));
""", r"""
red blue undefined blue 3
[ 'black', 'red', 'green', 'blue', 'yellow' ]
black yellow [ 'red', 'green', 'blue' ]
[ 'green' ] [ 'red', 'lime', 'teal', 'blue' ]
[ 'lime', 'teal' ] 4
[ 0, 10, 20, 30, 40 ] [ 0, 0, 0 ]
""", r"""
- `colors[5]` does not exist, so it is `undefined`; `at(-1)` is the last element.
- `splice(1, 1, "lime", "teal")` removes one element at index 1 (`"green"`) and inserts two.
- `slice(1, 3)` copies indexes 1 and 2 without changing `colors`.
- `Array.from({ length: 5 }, fn)` calls `fn(undefined, i)`; `_` is a conventional name for an unused parameter.
"""),
    C("Searching and copying", r"""
const nums = [4, 8, 15, 16, 23, 42];
console.log(nums.indexOf(15), nums.indexOf(99), nums.includes(42));
console.log(nums.find((n) => n > 10), nums.findIndex((n) => n > 10), nums.find((n) => n > 100));

const users = [{ id: 1, name: "Ada" }, { id: 2, name: "Linus" }];
console.log(users.indexOf({ id: 1, name: "Ada" }));
console.log(users.find((u) => u.id === 2).name);

const copy = [...nums];
copy.push(108);
console.log(nums.length, copy.length);

const shallow = [...users];
shallow[0].name = "Grace";
console.log(users[0].name);
const deep = structuredClone(users);
deep[1].name = "Ken";
console.log(users[1].name, deep[1].name);

const sortedCopy = nums.toReversed();
console.log(nums[0], sortedCopy[0], [1] === [1], Array.isArray(nums));
""", r"""
2 -1 true
15 2 undefined
-1
Linus
6 7
Grace
Linus Ken
4 42 false true
""", r"""
- `indexOf` with a new object literal finds nothing: it is a different object, even with equal contents.
- The spread copy is a new array, so pushing to it does not change `nums`.
- A shallow copy shares its element objects: renaming through `shallow` also renames in `users`.
- `structuredClone` copies the objects too.
- `toReversed()` returns a reversed copy and leaves `nums` as it was.
"""),
], links=links("array", "indexed"))

L2 = L("Transforming Arrays with map, filter and reduce", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- transform arrays with `map`, select with `filter` and combine with `reduce`,
- test arrays with `some` and `every`,
- chain array methods into readable data pipelines,
- choose between a loop and an array method.

## The idea

Most array processing is one of three things:

- **transform** every element: `map`,
- **select** some elements: `filter`,
- **combine** all elements into one value: `reduce`.

All three take a callback, call it for each element with `(element, index, array)`, and return a **new** value
without changing the original array.

## `map`

`arr.map(fn)` returns a new array of the same length with `fn(element)` for each element.

```js
[1, 2, 3].map((n) => n * n); // [1, 4, 9]
```

## `filter`

`arr.filter(fn)` returns a new array with only the elements for which `fn` returns truthy.

## `reduce`

`arr.reduce((accumulator, element) => newAccumulator, initialValue)` walks the array and carries an accumulator.
The final accumulator is the result.

```js
[5, 10, 20].reduce((sum, n) => sum + n, 0); // 35
```

Always pass the initial value. Without it, `reduce` starts with the first element, and an empty array throws
`TypeError: Reduce of empty array with no initial value`.

`reduce` can build any shape: a number, a string, an object that groups or counts items. When the logic becomes
long, a `for...of` loop may be clearer; readability wins.

## `some`, `every` and friends

- `some(fn)`: is there at least one element where `fn` is truthy? Stops at the first.
- `every(fn)`: is `fn` truthy for all elements? Stops at the first failure. `every` on an empty array is `true`.
- `forEach(fn)`: runs `fn` for each element for its side effect; returns `undefined` and cannot be stopped with
  `break`. Prefer `for...of` when you need `break` or `await`.
- `flat()` and `flatMap(fn)`: flatten nested arrays one level.
- `join(sep)`: builds a string.

## Chaining

Because `map` and `filter` return arrays, calls chain naturally:

```js
const total = orders
  .filter((o) => o.status === "paid")
  .map((o) => o.amount)
  .reduce((sum, a) => sum + a, 0);
```

Read it as a pipeline: keep the paid orders, take their amounts, add them up. One method per line keeps chains
readable.

## Loop or method?

| Situation | Prefer |
|---|---|
| Build a new array from each element | `map` |
| Keep some elements | `filter` |
| One result from all elements | `reduce` (or a loop if complex) |
| Need `break`, early exit or `await` in the body | `for...of` |
| Only side effects (printing) | `for...of` or `forEach` |

## Common mistakes

- **Forgetting to return from a block-bodied callback**: `map((n) => { n * 2 })` gives `[undefined, ...]`.
- **Using `map` for side effects** and ignoring the result; use `for...of`.
- **Omitting the initial value of `reduce`.**
- **Expecting `forEach` to return a new array.**
""", code=[
    C("map, filter, reduce, some and every", r"""
const prices = [12.5, 3, 47.99, 8, 120];
const withTax = prices.map((p) => Math.round(p * 1.2 * 100) / 100);
const cheap = prices.filter((p) => p < 10);
const total = prices.reduce((sum, p) => sum + p, 0);
console.log(withTax);
console.log(cheap);
console.log(total.toFixed(2));
console.log(prices.some((p) => p > 100), prices.every((p) => p > 0), [].every((p) => p > 0));
console.log(prices.map((p, i) => `${i}:${p}`).join(" | "));
console.log([[1, 2], [3], [4, 5]].flat(), ["a b", "c"].flatMap((s) => s.split(" ")));
try {
  [].reduce((a, b) => a + b);
} catch (err) {
  console.log(err.message);
}
""", r"""
[ 15, 3.6, 57.59, 9.6, 144 ]
[ 3, 8 ]
191.49
true true true
0:12.5 | 1:3 | 2:47.99 | 3:8 | 4:120
[ 1, 2, 3, 4, 5 ] [ 'a', 'b', 'c' ]
Reduce of empty array with no initial value
""", r"""
- `map` keeps the length; rounding to cents keeps the numbers tidy.
- `filter` keeps only prices below 10.
- `reduce` starts at 0 and adds each price.
- `every` on an empty array is vacuously true.
- The callback's second argument is the index.
- `reduce` without an initial value on an empty array throws.
"""),
    C("A data pipeline: orders report", r"""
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
""", r"""
Paid orders: 3, revenue: 400
{ Ana: 180, Cy: 220 }
{ paid: 3, pending: 1, cancelled: 1 }
#1 Ana, #3 Ana, #4 Cy
""", r"""
- `reduce` with an object accumulator groups amounts by customer; `?? 0` starts a missing key at zero.
- The same pattern counts items per status.
- The final chain filters, formats and joins in three readable steps.
"""),
], links=links("array", "arrow"))

L3 = L("Sorting and Multidimensional Arrays", 35, r"""
## Learning objectives

By the end of this lesson you will be able to:

- sort numbers and strings correctly with a comparator,
- sort objects by one or more keys,
- work with arrays of arrays (grids and tables),
- avoid the default-sort and mutation pitfalls.

## The default sort is a string sort

`arr.sort()` without arguments converts elements to strings and sorts them by UTF-16 code units. For numbers that is
wrong: `[10, 9, 1].sort()` gives `[1, 10, 9]`.

## Comparators

Pass a function `(a, b) => number`:

- negative: `a` comes first,
- positive: `b` comes first,
- zero: keep their order.

```js
nums.sort((a, b) => a - b);   // ascending numbers
nums.sort((a, b) => b - a);   // descending
words.sort((a, b) => a.localeCompare(b)); // human alphabetical order
```

`localeCompare` handles case and accents sensibly; plain `<` puts all upper-case letters before lower-case ones.

## Sorting objects by several keys

Compare by the first key; if equal, compare by the next:

```js
people.sort((a, b) => a.city.localeCompare(b.city) || b.age - a.age);
```

`||` moves to the second comparison only when the first returns 0. JavaScript's sort is **stable**: elements that
compare equal keep their original order.

## Sort mutates

`sort` and `reverse` change the array in place (and return it). To keep the original, use `toSorted(fn)` and
`toReversed()` (ES2023), or sort a copy: `[...arr].sort(fn)`.

## Arrays of arrays

A grid is an array of rows, each row an array: `grid[row][col]`. Loop with nested loops or `map` inside `map`.
Transposing (rows to columns) and summing rows/columns are common exercises and appear in real code (spreadsheets,
game boards, images).

## Common mistakes

- **Sorting numbers without a comparator.**
- **Returning a boolean from a comparator** (`(a, b) => a > b`): it never returns a negative number, so the result is
  wrong in some engines and cases.
- **Sorting shared data in place** and surprising other code.
- **Creating a grid with `Array(3).fill([])`**: every row is the same array. Use `Array.from({ length: 3 }, () => [])`.
""", code=[
    C("Sorting numbers, strings and objects", r"""
const nums = [10, 9, 1, 100, 25];
console.log([...nums].sort());
console.log(nums.toSorted((a, b) => a - b));
console.log(nums.toSorted((a, b) => b - a));
console.log(nums);

const words = ["banana", "Apple", "cherry", "apple"];
console.log([...words].sort());
console.log(words.toSorted((a, b) => a.localeCompare(b, "en")));

const people = [
  { name: "Ana", city: "Pune", age: 31 },
  { name: "Ben", city: "Delhi", age: 25 },
  { name: "Cy", city: "Pune", age: 40 },
  { name: "Dee", city: "Delhi", age: 25 },
];
const sorted = people.toSorted((a, b) => a.city.localeCompare(b.city) || b.age - a.age);
for (const p of sorted) {
  console.log(p.city, p.age, p.name);
}
""", r"""
[ 1, 10, 100, 25, 9 ]
[ 1, 9, 10, 25, 100 ]
[ 100, 25, 10, 9, 1 ]
[ 10, 9, 1, 100, 25 ]
[ 'Apple', 'apple', 'banana', 'cherry' ]
[ 'apple', 'Apple', 'banana', 'cherry' ]
""" + "Delhi 25 Ben\nDelhi 25 Dee\nPune 40 Cy\nPune 31 Ana", r"""
- The default sort compares strings: `"100"` comes before `"25"` because `"1"` < `"2"`.
- `toSorted` leaves `nums` unchanged.
- With the `en` locale, `localeCompare` sorts lower case before upper case for otherwise equal words.
- Ben and Dee are equal on both keys, so the stable sort keeps their original order.
"""),
    C("Working with a grid", r"""
const grid = [
  [3, 8, 1],
  [9, 2, 7],
  [4, 6, 5],
];
const rowSums = grid.map((row) => row.reduce((s, v) => s + v, 0));
const colSums = grid[0].map((_, c) => grid.reduce((s, row) => s + row[c], 0));
const transposed = grid[0].map((_, c) => grid.map((row) => row[c]));
console.log("row sums:", rowSums);
console.log("col sums:", colSums);
for (const row of transposed) {
  console.log(row.join(" "));
}
const bad = Array(2).fill([]);
bad[0].push("x");
const good = Array.from({ length: 2 }, () => []);
good[0].push("x");
console.log(bad, good);
""", r"""
row sums: [ 12, 18, 15 ]
col sums: [ 16, 16, 13 ]
3 9 4
8 2 6
1 7 5
[ [ 'x' ], [ 'x' ] ] [ [ 'x' ], [] ]
""", r"""
- Each row is reduced to its sum with `map` + `reduce`.
- For column sums, `grid[0].map((_, c) => ...)` loops over column indexes.
- `fill([])` puts the same array object in every slot; `Array.from` calls the function per slot.
"""),
], links=links("array"))

PRACTICE = L("Practice: Arrays", 50, r"""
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
""", code=[
    C("Solution 1: shopping list", r"""
const list = ["milk", "eggs"];
list.push("bread");
list.unshift("coffee");
const i = list.indexOf("eggs");
if (i !== -1) {
  list.splice(i, 1);
}
list.forEach((item, index) => console.log(`${index + 1}. ${item}`));
""", r"""
1. coffee
2. milk
3. bread
""", r"""
- Always check `indexOf` for `-1` before `splice`: `splice(-1, 1)` would remove the LAST element.
"""),
    C("Solution 2: exam statistics", r"""
const scores = [78, 92, 64, 88, 92, 55, 71];
const avg = scores.reduce((s, v) => s + v, 0) / scores.length;
console.log("average:", avg.toFixed(1));
console.log("max:", Math.max(...scores), "min:", Math.min(...scores));
console.log("passed:", scores.filter((s) => s >= 60).length);
console.log("sorted:", scores.toSorted((a, b) => b - a).join(" "));
console.log("distinct:", [...new Set(scores)].join(" "));
""", r"""
average: 77.1
max: 92 min: 55
passed: 6
sorted: 92 92 88 78 71 64 55
distinct: 78 92 64 88 55 71
""", r"""
- 540 / 7 = 77.142..., shown as 77.1.
- `Math.max(...scores)` spreads the array into separate arguments.
- A `Set` keeps one copy of each value in insertion order (module 8); spreading it back gives an array.
"""),
    C("Solution 3: word frequency", r"""
const text = "the cat and the hat and the bat";
const counts = text.split(" ").reduce((acc, w) => {
  acc[w] = (acc[w] ?? 0) + 1;
  return acc;
}, {});
const ranked = Object.entries(counts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
for (const [word, n] of ranked) {
  console.log(word, n);
}
""", r"""
the 3
and 2
bat 1
cat 1
hat 1
""", r"""
- `Object.entries` turns the counts object into `[word, count]` pairs (module 6) that can be sorted.
- Ties on count are broken alphabetically by `||`.
"""),
    C("Solution 4: fixed marks", r"""
const marks = [40, 100, 9, 75];
const top = Math.max(...marks);
const doubled = marks.map((m) => m * 2);
console.log(top, doubled);
""", r"""
100 [ 80, 200, 18, 150 ]
""", r"""
- No sorting is needed to find a maximum; the original order is preserved.
"""),
    C("Solution 5: restock list", r"""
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
""", r"""
A1 Pens     order 35
D4 Tape     order 11
C3 Stapler  order 7
Total units: 53
""", r"""
- Filter, map to a smaller result object, sort, then summarise: a typical reporting pipeline.
"""),
])

QUIZ = L("Quiz: Arrays", 20, r"""
## Learning objectives

- check your understanding of array methods.
""", quiz=[
    Q("output", "What does this print?", "`[ 1, 10, 2 ]`", "Without a comparator, elements are compared as strings.",
      code="console.log([10, 2, 1].sort());"),
    Q("mcq", "Which method returns a new array and does NOT change the original?", 2,
      "`slice` copies; `splice`, `push` and `sort` mutate.", options=["splice", "push", "slice", "sort"]),
    Q("output", "What does this print?", "`6`", "reduce adds 1 + 2 + 3 starting at 0.",
      code="console.log([1, 2, 3].reduce((acc, n) => acc + n, 0));"),
    Q("multi", "Which calls return `true`?", [0, 3],
      "`includes` finds 2; `[1].includes(\"1\")` is false (strict); `some` on empty is false; `every` on empty is true.",
      options=["[1, 2].includes(2)", "[1].includes(\"1\")", "[].some((x) => true)", "[].every((x) => false)"]),
    Q("truefalse", "`[1, 2] === [1, 2]` is true.", False, "Arrays are compared by identity, and these are two different arrays."),
    Q("fill", "To sort numbers ascending, call `nums.sort((a, b) => ______)`.", "`a - b`",
      "A negative result puts `a` first."),
    Q("debug", "Why does this print `[ undefined, undefined ]`?", "The callback has a block body without `return`. Use `(n) => n + 1`.",
      "Braces make a function body.", code="console.log([1, 2].map((n) => { n + 1 }));"),
    Q("output", "What does this print?", "`3 [ 'b' ]`", "`find` returns the element 3; `filter` keeps strings of length 1 equal to \"b\".", code=r"""
console.log([1, 3, 5].find((n) => n > 2), ["a", "b"].filter((s) => s === "b"));
"""),
    Q("short", "Why is `Array(3).fill([])` a poor way to create three empty rows?",
      "`fill` puts the same array object in every slot, so pushing into one row changes all rows. Use `Array.from({ length: 3 }, () => [])`.",
      "Each row must be a separate object."),
    Q("mcq", "Which ES2023 method returns a sorted copy of an array without mutating the original array?", 2,
      "`toSorted()` returns a new sorted array, whereas `sort()` mutates the array in place.",
      options=["sort()", "orderBy()", "toSorted()", "slice().push()"]),
])

ASSIGN = L("Assignment: Student Grade Book", 55, r"""
## Learning objectives

- use declarative array pipelines (`map`, `filter`, `reduce`, `flatMap`, `every`, `some`) to analyse tabular data,
- sort without mutating input arrays using ES2023 `toSorted`,
- format ranking and statistical summaries accurately.

## Design notes and edge cases

Keep the original `students` array untouched by avoiding in-place `.sort()` directly on `students` or derived arrays you still need in original order. When using `reduce` to find the maximum element, ensure the array is non-empty (or supply an explicit initial accumulator) so an empty cohort would not throw a `TypeError`.
""", assignment={
    "title": "Student grade book",
    "brief": "Analyse a grade book stored as an array of students, each with an array of marks, using array methods.",
    "requirements": [
        "Data: Asha [88, 92, 79], Bilal [65, 70, 58], Chen [95, 98, 100], Dana [45, 52, 61], Emil [72, 68, 80].",
        "Compute each student's average (one decimal) with `map` and `reduce` without changing the input.",
        "Print a ranking sorted by average descending, with position, name and average.",
        "Print the class average, the names of students below 60 average, and whether every student has at least one mark >= 60 (`every` + `some`).",
        "Print the best single mark in the class and who got it.",
    ],
    "rubric": [("Correct averages without mutating input", 25), ("Correct ranking", 20),
               ("Correct class statistics with filter/every/some", 25), ("Best single mark found correctly", 15),
               ("Readable pipeline code", 15)],
    "hints": ["`flatMap` can turn every student into `{ name, mark }` pairs to find the best mark."],
    "solution": C("Grade book reference solution", r"""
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
""", r"""
1. Chen   97.7
2. Asha   86.3
3. Emil   73.3
4. Bilal  64.3
5. Dana   52.7
Class average: 74.9
Below 60: Dana
Everyone has a mark >= 60: true
Best mark: 100 by Chen
""", r"""
- Averages: Chen 293/3 = 97.67, Asha 259/3 = 86.33, Emil 220/3 = 73.33, Bilal 193/3 = 64.33, Dana 158/3 = 52.67.
- The class average of the rounded averages is 374.3 / 5 = 74.86, shown as 74.9.
- `reduce` without an initial value is safe here because the array is known to be non-empty.
"""),
})

MODULE = M("Arrays", "Creating and changing arrays, searching, transforming with map/filter/reduce, sorting and working with grids.", [
    S("Concepts", "Array basics, transformations and sorting.", [L1, L2, L3]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
