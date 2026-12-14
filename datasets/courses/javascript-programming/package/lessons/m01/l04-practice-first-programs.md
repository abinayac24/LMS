## Learning objectives

- practise writing, running and fixing small Node.js programs,
- use `console.log` and template literals confidently,
- read error messages and locate the problem.

## How to use this practice lesson

Each exercise has a level. Write your own solution in a new file before reading the solution. Solutions that are
complete programs are given as runnable examples below with their exact output.

## Exercise 1 (beginner): Business card

Print a four-line "business card" with your name, role, city and e-mail, each line starting with a label. Use one
`const` per value and template literals.

## Exercise 2 (beginner): Arithmetic table

Store two numbers `a = 17` and `b = 5` and print their sum, difference, product, quotient (two decimals) and
remainder, one per line, in the form `17 + 5 = 22`.

## Exercise 3 (intermediate): Unit converter

A recipe needs 250 grams of flour and 0.4 litres of milk. Print both amounts in ounces (1 g = 0.035274 oz) and in
US cups (1 l = 4.22675 cups), rounded to one decimal.

## Exercise 4 (debugging)

This program should print `Welcome, Asha! You have 3 new messages.` but it fails. Find every problem before you look
at the explanation.

```js
const name = "Asha"
const count = 3;
Console.log("Welcome, ${name}! You have " + count + " new messages.');
```

Problems:

1. `Console` must be `console` (`ReferenceError: Console is not defined`).
2. The string starts with `"` and ends with `'`: a `SyntaxError`.
3. `${name}` inside double quotes is not replaced. Use a template literal for the whole message.

The first line's missing semicolon is not an error (automatic semicolon insertion adds it) but add it for
consistency.

## Exercise 5 (advanced): Real-world scenario, a till slip

A cafe sells 2 coffees at 2.80, 1 sandwich at 5.45 and 3 cookies at 1.20. Print a till slip with one line per item
(name, quantity, line total with two decimals), a subtotal, 8% tax and the total, aligned with `padEnd` and
`padStart` (a string method that pads to a width; see the solution).

#### Example: Solution 2: arithmetic table

```js
const a = 17;
const b = 5;
console.log(`${a} + ${b} = ${a + b}`);
console.log(`${a} - ${b} = ${a - b}`);
console.log(`${a} * ${b} = ${a * b}`);
console.log(`${a} / ${b} = ${(a / b).toFixed(2)}`);
console.log(`${a} % ${b} = ${a % b}`);
```

Expected output:

```text
17 + 5 = 22
17 - 5 = 12
17 * 5 = 85
17 / 5 = 3.40
17 % 5 = 2
```

- `%` is the remainder operator: 17 = 3 * 5 + 2.
- The quotient is wrapped in parentheses before `.toFixed(2)` so the method applies to the result.

#### Example: Solution 3: unit converter

```js
const flourGrams = 250;
const milkLitres = 0.4;
const OZ_PER_GRAM = 0.035274;
const CUPS_PER_LITRE = 4.22675;

console.log(`Flour: ${flourGrams} g = ${(flourGrams * OZ_PER_GRAM).toFixed(1)} oz`);
console.log(`Milk: ${milkLitres} l = ${(milkLitres * CUPS_PER_LITRE).toFixed(1)} cups`);
```

Expected output:

```text
Flour: 250 g = 8.8 oz
Milk: 0.4 l = 1.7 cups
```

- Constants in UPPER_CASE name fixed conversion factors, a common convention.
- 250 * 0.035274 = 8.8185, shown as `8.8`; 0.4 * 4.22675 = 1.6907, shown as `1.7`.

#### Example: Solution 4: fixed welcome message

```js
const name = "Asha";
const count = 3;
console.log(`Welcome, ${name}! You have ${count} new messages.`);
```

Expected output:

```text
Welcome, Asha! You have 3 new messages.
```

- One template literal replaces the mix of quote styles and `+` operators.

#### Example: Solution 5: till slip

```js
const tax = 0.08;
const coffee = 2 * 2.8;
const sandwich = 1 * 5.45;
const cookies = 3 * 1.2;
const subtotal = coffee + sandwich + cookies;
const taxAmount = subtotal * tax;

console.log("Coffee".padEnd(10) + "x2".padStart(4) + coffee.toFixed(2).padStart(8));
console.log("Sandwich".padEnd(10) + "x1".padStart(4) + sandwich.toFixed(2).padStart(8));
console.log("Cookie".padEnd(10) + "x3".padStart(4) + cookies.toFixed(2).padStart(8));
console.log("-".repeat(22));
console.log("Subtotal".padEnd(14) + subtotal.toFixed(2).padStart(8));
console.log("Tax 8%".padEnd(14) + taxAmount.toFixed(2).padStart(8));
console.log("Total".padEnd(14) + (subtotal + taxAmount).toFixed(2).padStart(8));
```

Expected output:

```text
Coffee      x2    5.60
Sandwich    x1    5.45
Cookie      x3    3.60
----------------------
Subtotal         14.65
Tax 8%            1.17
Total            15.82
```

- `padEnd(10)` adds spaces after a string until it is 10 characters long; `padStart(8)` adds them in front, which
  right-aligns numbers.
- `"-".repeat(22)` builds a separator line.
- Money is calculated with floating-point numbers here; `toFixed(2)` rounds for display. Module 2 explains why
  values such as `0.1 + 0.2` are not exact and how real billing code avoids it (working in cents).
