## Learning objectives

By the end of this lesson you will be able to:

- loop over arrays and strings with `for...of`,
- get indexes with `entries()`,
- loop over object keys with `for...in` and know when not to use it,
- build simple text patterns with nested loops.

## `for...of`

`for (const item of iterable)` visits each **value** of an iterable: arrays, strings, Maps, Sets and more. It is the
clearest loop when you do not need the index. Use `const` because each iteration gets a fresh binding.

To get the index as well, iterate over `array.entries()`, which yields `[index, value]` pairs that you can
destructure: `for (const [i, value] of list.entries())`.

Strings are iterable by character (strictly, by Unicode code point, so emoji are not split).

## `for...in`

`for (const key in object)` visits the **keys** (property names) of an object, as strings. It is meant for plain
objects. Avoid it for arrays: the keys are strings (`"0"`, `"1"`), and it also visits inherited enumerable
properties. For objects, `Object.keys`, `Object.values` and `Object.entries` (module 6) with `for...of` are usually
preferred.

| Loop | Visits | Use for |
|---|---|---|
| `for (let i = 0; ...)` | numbers you control | indexes, steps, counting |
| `for...of` | values of an iterable | arrays, strings, Map, Set |
| `for...in` | keys of an object (strings) | plain objects (rarely) |
| `while` | until a condition fails | unknown repetition count |

## Nested loops

A loop inside a loop runs the inner loop completely for each outer iteration. With an outer loop of `n` and inner
loop of `m` iterations, the body runs `n * m` times. Nested loops are natural for grids, tables and comparing every
pair of items.

## Common mistakes

- **Using `for...in` on an array** and getting string indexes.
- **`for (item of list)` without `const`**, which creates an undeclared global (an error in strict mode).
- **Changing an array's length while looping over it** with `for...of`; build a new array instead.

#### Example: for...of over arrays and strings

```js
const fruits = ["apple", "banana", "cherry"];
for (const fruit of fruits) {
  console.log(fruit.toUpperCase());
}
for (const [index, fruit] of fruits.entries()) {
  console.log(`${index + 1}. ${fruit}`);
}
let vowels = 0;
for (const ch of "JavaScript loops") {
  if ("aeiou".includes(ch.toLowerCase())) {
    vowels++;
  }
}
console.log("vowels:", vowels);
```

Expected output:

```text
APPLE
BANANA
CHERRY
1. apple
2. banana
3. cherry
vowels: 5
```

- `entries()` yields `[index, value]` pairs; `[index, fruit]` unpacks each pair.
- `"aeiou".includes(ch)` tests whether the character is a vowel: a, a, i, o, o.

#### Example: for...in on an object versus an array

```js
const stock = { pens: 12, pads: 0, clips: 40 };
for (const item in stock) {
  console.log(item, stock[item]);
}
const arr = [10, 20];
for (const k in arr) {
  console.log(k, typeof k);
}
```

Expected output:

```text
pens 12
pads 0
clips 40
0 string
1 string
```

- `stock[item]` reads the property whose name is in `item`.
- For an array, `for...in` gives the indexes as strings, a reason to prefer `for...of`.

#### Example: Nested loops: a right triangle and a times table

```js
for (let row = 1; row <= 4; row++) {
  let line = "";
  for (let col = 1; col <= row; col++) {
    line += "*";
  }
  console.log(line);
}
for (let r = 1; r <= 3; r++) {
  let line = "";
  for (let c = 1; c <= 4; c++) {
    line += String(r * c).padStart(3);
  }
  console.log(line);
}
```

Expected output:

```text
*
**
***
****
  1  2  3  4
  2  4  6  8
  3  6  9 12
```

- The inner loop of the triangle runs `row` times, so each line is one star longer.
- The table's inner loop builds one row of products, padded to 3 characters each.
