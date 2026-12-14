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

#### Example: Sorting numbers, strings and objects

```js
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
```

Expected output:

```text
[ 1, 10, 100, 25, 9 ]
[ 1, 9, 10, 25, 100 ]
[ 100, 25, 10, 9, 1 ]
[ 10, 9, 1, 100, 25 ]
[ 'Apple', 'apple', 'banana', 'cherry' ]
[ 'apple', 'Apple', 'banana', 'cherry' ]
Delhi 25 Ben
Delhi 25 Dee
Pune 40 Cy
Pune 31 Ana
```

- The default sort compares strings: `"100"` comes before `"25"` because `"1"` < `"2"`.
- `toSorted` leaves `nums` unchanged.
- With the `en` locale, `localeCompare` sorts lower case before upper case for otherwise equal words.
- Ben and Dee are equal on both keys, so the stable sort keeps their original order.

#### Example: Working with a grid

```js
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
```

Expected output:

```text
row sums: [ 12, 18, 15 ]
col sums: [ 16, 16, 13 ]
3 9 4
8 2 6
1 7 5
[ [ 'x' ], [ 'x' ] ] [ [ 'x' ], [] ]
```

- Each row is reduced to its sum with `map` + `reduce`.
- For column sums, `grid[0].map((_, c) => ...)` loops over column indexes.
- `fill([])` puts the same array object in every slot; `Array.from` calls the function per slot.
