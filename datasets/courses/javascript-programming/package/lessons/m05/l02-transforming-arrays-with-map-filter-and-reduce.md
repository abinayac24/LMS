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

#### Example: map, filter, reduce, some and every

```js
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
```

Expected output:

```text
[ 15, 3.6, 57.59, 9.6, 144 ]
[ 3, 8 ]
191.49
true true true
0:12.5 | 1:3 | 2:47.99 | 3:8 | 4:120
[ 1, 2, 3, 4, 5 ] [ 'a', 'b', 'c' ]
Reduce of empty array with no initial value
```

- `map` keeps the length; rounding to cents keeps the numbers tidy.
- `filter` keeps only prices below 10.
- `reduce` starts at 0 and adds each price.
- `every` on an empty array is vacuously true.
- The callback's second argument is the index.
- `reduce` without an initial value on an empty array throws.

#### Example: A data pipeline: orders report

```js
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
```

Expected output:

```text
Paid orders: 3, revenue: 400
{ Ana: 180, Cy: 220 }
{ paid: 3, pending: 1, cancelled: 1 }
#1 Ana, #3 Ana, #4 Cy
```

- `reduce` with an object accumulator groups amounts by customer; `?? 0` starts a missing key at zero.
- The same pattern counts items per status.
- The final chain filters, formats and joins in three readable steps.
