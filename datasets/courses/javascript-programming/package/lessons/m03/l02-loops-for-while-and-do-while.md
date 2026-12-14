## Learning objectives

By the end of this lesson you will be able to:

- repeat work with `for`, `while` and `do...while`,
- choose the right loop for counted and conditional repetition,
- control loops with `break`, `continue` and labels,
- avoid infinite loops and off-by-one errors.

## The counting `for` loop

```js
for (let i = 0; i < 5; i++) {
  console.log(i);
}
```

The header has three parts separated by semicolons:

1. **initialisation**, run once: `let i = 0`,
2. **condition**, checked before every iteration: `i < 5`,
3. **update**, run after every iteration: `i++`.

Because `i` is declared with `let` in the header, each iteration gets its own copy and `i` does not exist after the
loop. Counting from 0 with `<` is the convention for indexes: it runs exactly `n` times.

## `while`

`while (condition) { ... }` repeats as long as the condition is truthy. Use it when you do not know the number of
iterations in advance: reading until input ends, retrying until success, halving until a value is small.

## `do...while`

The body runs once **before** the condition is checked, so it always runs at least once. Useful for menus and
"try, then check" logic.

## `break` and `continue`

- `break` leaves the loop immediately.
- `continue` skips the rest of this iteration and goes to the next one (in a `for` loop, the update still runs).

In nested loops `break` only leaves the inner loop. A **label** (`outer:` before a loop) lets you write
`break outer;` to leave both. Labels are rare; often a function with `return` is clearer.

## Infinite loops

If the condition never becomes false, the loop never ends and the program hangs (press Ctrl+C in the terminal).
Check that something in the body moves towards ending the loop. `while (true)` with a `break` inside is legitimate,
but make sure the break is reachable.

## Off-by-one errors

The most common loop bug is running one time too many or too few. Ask: what is the first value, what is the last
value, and is the comparison `<` or `<=`? Testing the smallest cases (0 and 1 items) by hand catches most of these.

## Common mistakes

- **`for (let i = 0; i <= arr.length; i++)`** reads one element past the end (`undefined`).
- **Modifying the loop variable inside the body** as well as in the header.
- **Forgetting to update the variable in a `while` loop.**
- **Using `var` in the header**, so the variable leaks out of the loop.

#### Example: Counting, summing and a multiplication row

```js
let sum = 0;
for (let i = 1; i <= 10; i++) {
  sum += i;
}
console.log("Sum 1..10 =", sum);

let row = "";
for (let i = 1; i <= 5; i++) {
  row += String(7 * i).padStart(4);
}
console.log("7 times:" + row);

for (let i = 10; i > 0; i -= 3) {
  console.log("countdown", i);
}
```

Expected output:

```text
Sum 1..10 = 55
7 times:   7  14  21  28  35
countdown 10
countdown 7
countdown 4
countdown 1
```

- `i <= 10` includes 10 because we want the numbers 1 to 10.
- `padStart(4)` right-aligns each product in four characters.
- The update can be any expression: `i -= 3` counts down in steps of three.

#### Example: while, do...while and digit processing

```js
let n = 9045;
let digits = 0;
let digitSum = 0;
while (n > 0) {
  digitSum += n % 10;
  n = Math.floor(n / 10);
  digits++;
}
console.log(`digits: ${digits}, digit sum: ${digitSum}`);

let balance = 1000;
let years = 0;
while (balance < 2000) {
  balance *= 1.07;
  years++;
}
console.log(`doubles after ${years} years: ${balance.toFixed(2)}`);

let attempts = 0;
do {
  attempts++;
  console.log("attempt", attempts);
} while (attempts < 0);
```

Expected output:

```text
digits: 4, digit sum: 18
doubles after 11 years: 2104.85
attempt 1
```

- `n % 10` is the last digit; dividing by 10 and flooring removes it. 9 + 0 + 4 + 5 = 18.
- The second loop does not know in advance how many years are needed, so `while` fits.
- The `do...while` body runs once even though `attempts < 0` is false from the start.

#### Example: break, continue and a labelled break

```js
for (let i = 1; i <= 10; i++) {
  if (i % 3 === 0) {
    continue;
  }
  if (i > 7) {
    break;
  }
  console.log("i =", i);
}

let found = null;
outer: for (let r = 0; r < 3; r++) {
  for (let c = 0; c < 3; c++) {
    if (r * c === 2) {
      found = `row ${r}, col ${c}`;
      break outer;
    }
  }
}
console.log("first product of 2 at", found);
```

Expected output:

```text
i = 1
i = 2
i = 4
i = 5
i = 7
first product of 2 at row 1, col 2
```

- Multiples of 3 are skipped with `continue`; at `i = 8` the `break` ends the loop.
- `break outer` leaves both loops as soon as the first matching cell is found.
