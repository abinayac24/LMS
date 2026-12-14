## Learning objectives

- practise writing small functions with parameters, defaults and returns,
- use callbacks and closures in simple situations,
- find bugs in function code.

## Exercise 1 (beginner): BMI helper

Write `bmi(weightKg, heightM)` returning the BMI rounded to one decimal (as a number) and `bmiCategory(value)`
returning `"underweight"` (< 18.5), `"normal"` (< 25), `"overweight"` (< 30) or `"obese"`. Print both for three people.

## Exercise 2 (intermediate): Statistics with rest parameters

Write `stats(...values)` returning an object `{ count, min, max, mean }`. For no values return
`{ count: 0, min: null, max: null, mean: null }`.

## Exercise 3 (intermediate): A function factory

Write `makeFormatter(currency, decimals = 2)` that returns a function formatting a number as e.g. `EUR 12.50`.

## Exercise 4 (debugging)

```js
const area = (w, h) => { w * h };
function label(shape, w, h) {
  console.log(`${shape}: ${area(w, h)}`);
}
const text = label("rect", 3, 4);
console.log(text.toUpperCase());
```

Expected `RECT: 12`. Bugs: (1) the block-bodied arrow does not return, so `area` gives `undefined`; use `(w, h) => w * h`.
(2) `label` prints instead of returning, so `text` is `undefined` and `toUpperCase` throws
`TypeError: Cannot read properties of undefined`. Return the string.

## Exercise 5 (advanced): Real-world scenario, a discount engine

A shop applies rules in order: members get 10% off, orders over 100 get another 5 off (a fixed amount, applied after
the percentage), and a coupon `"WELCOME"` gives 15% off the original price instead of the member discount if that is
better. Write `finalPrice(total, { member = false, coupon = "" } = {})` and test it on four orders.

#### Example: Solution 1: BMI helper

```js
function bmi(weightKg, heightM) {
  return Math.round((weightKg / (heightM * heightM)) * 10) / 10;
}
function bmiCategory(value) {
  if (value < 18.5) return "underweight";
  if (value < 25) return "normal";
  if (value < 30) return "overweight";
  return "obese";
}
for (const [name, w, h] of [["Ana", 52, 1.7], ["Ben", 80, 1.8], ["Cy", 95, 1.75]]) {
  const value = bmi(w, h);
  console.log(`${name}: ${value} (${bmiCategory(value)})`);
}
```

Expected output:

```text
Ana: 18 (underweight)
Ben: 24.7 (normal)
Cy: 31 (obese)
```

- Multiplying by 10, rounding and dividing by 10 rounds to one decimal and keeps a number (unlike `toFixed`).
- 52 / 2.89 = 17.99 -> 18; 80 / 3.24 = 24.69 -> 24.7; 95 / 3.0625 = 31.02 -> 31.

#### Example: Solution 2: statistics with rest parameters

```js
function stats(...values) {
  if (values.length === 0) {
    return { count: 0, min: null, max: null, mean: null };
  }
  let min = values[0];
  let max = values[0];
  let total = 0;
  for (const v of values) {
    if (v < min) min = v;
    if (v > max) max = v;
    total += v;
  }
  return { count: values.length, min, max, mean: total / values.length };
}
console.log(stats(4, 8, 15, 16, 23, 42));
console.log(stats());
```

Expected output:

```text
{ count: 6, min: 4, max: 42, mean: 18 }
{ count: 0, min: null, max: null, mean: null }
```

- `{ count: ..., min, max, ... }` uses shorthand properties for variables with the same name.
- Starting `min`/`max` at the first value avoids assuming any range.

#### Example: Solution 3: formatter factory

```js
function makeFormatter(currency, decimals = 2) {
  return (amount) => `${currency} ${amount.toFixed(decimals)}`;
}
const eur = makeFormatter("EUR");
const jpy = makeFormatter("JPY", 0);
console.log(eur(12.5), eur(3));
console.log(jpy(1500.4));
```

Expected output:

```text
EUR 12.50 EUR 3.00
JPY 1500
```

- Each returned arrow remembers its own `currency` and `decimals` (a closure).

#### Example: Solution 4: fixed area label

```js
const area = (w, h) => w * h;
function label(shape, w, h) {
  return `${shape}: ${area(w, h)}`;
}
const text = label("rect", 3, 4);
console.log(text.toUpperCase());
```

Expected output:

```text
RECT: 12
```

- The concise arrow returns its expression; `label` now returns the string so the caller can transform it.

#### Example: Solution 5: discount engine

```js
function finalPrice(total, { member = false, coupon = "" } = {}) {
  const memberPrice = member ? total * 0.9 : total;
  const couponPrice = coupon === "WELCOME" ? total * 0.85 : total;
  let price = Math.min(memberPrice, couponPrice);
  if (total > 100) {
    price -= 5;
  }
  return Math.round(price * 100) / 100;
}
console.log(finalPrice(80));
console.log(finalPrice(80, { member: true }));
console.log(finalPrice(200, { member: true, coupon: "WELCOME" }));
console.log(finalPrice(120, { coupon: "SPRING" }));
```

Expected output:

```text
80
72
165
115
```

- The second parameter is an options object with defaults, destructured in the parameter list (module 8 explains the
  syntax); `= {}` lets callers omit it entirely.
- For 200 with both: member 180, coupon 170, the better is 170, minus 5 = 165.
- An unknown coupon changes nothing: 120 - 5 = 115.
