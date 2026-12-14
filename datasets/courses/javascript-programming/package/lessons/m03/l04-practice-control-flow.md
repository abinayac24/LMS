## Learning objectives

- practise branching and looping on realistic small problems,
- find and fix loop bugs.

## Exercise 1 (beginner): FizzBuzz

Print the numbers 1 to 15, but `Fizz` for multiples of 3, `Buzz` for multiples of 5 and `FizzBuzz` for multiples of
both. Hint: test the combined case first.

## Exercise 2 (beginner): Leap years

A year is a leap year if it is divisible by 4, except century years, which must be divisible by 400. Print whether
1900, 2000, 2024 and 2026 are leap years.

## Exercise 3 (intermediate): Prime numbers

Print every prime below 30 on one line. A number `n > 1` is prime if no number from 2 to `Math.sqrt(n)` divides it.

## Exercise 4 (debugging): The average that never finishes

```js
const temps = [21, 23, 19, 25];
let total = 0;
let i = 0;
while (i <= temps.length) {
  total += temps[i];
}
console.log(total / temps.length);
```

Two bugs: `i` is never incremented, so the loop never ends; and `<=` would read `temps[4]` (`undefined`), making the
total `NaN`. Use `i < temps.length` and `i++`, or simply `for...of`.

## Exercise 5 (advanced): Real-world scenario, a parking fee

A car park charges: first 30 minutes free, then 2.00 per started hour, maximum 15.00 per day. Parking more than 24
hours is charged per started day at the daily maximum. Compute the fee for 20, 31, 150, 600 and 1500 minutes.

#### Example: Solution 1: FizzBuzz

```js
const out = [];
for (let i = 1; i <= 15; i++) {
  if (i % 15 === 0) {
    out.push("FizzBuzz");
  } else if (i % 3 === 0) {
    out.push("Fizz");
  } else if (i % 5 === 0) {
    out.push("Buzz");
  } else {
    out.push(String(i));
  }
}
console.log(out.join(" "));
```

Expected output:

```text
1 2 Fizz 4 Buzz Fizz 7 8 Fizz Buzz 11 Fizz 13 14 FizzBuzz
```

- A number divisible by both 3 and 5 is divisible by 15; testing it first prevents the `Fizz` branch from catching it.

#### Example: Solution 2: leap years

```js
for (const year of [1900, 2000, 2024, 2026]) {
  const leap = (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
  console.log(year, leap ? "is a leap year" : "is not a leap year");
}
```

Expected output:

```text
1900 is not a leap year
2000 is a leap year
2024 is a leap year
2026 is not a leap year
```

- The rule fits in one boolean expression; parentheses make the grouping explicit.

#### Example: Solution 3: primes below 30

```js
const primes = [];
for (let n = 2; n < 30; n++) {
  let isPrime = true;
  for (let d = 2; d <= Math.sqrt(n); d++) {
    if (n % d === 0) {
      isPrime = false;
      break;
    }
  }
  if (isPrime) {
    primes.push(n);
  }
}
console.log(primes.join(", "));
```

Expected output:

```text
2, 3, 5, 7, 11, 13, 17, 19, 23, 29
```

- A divisor larger than the square root would pair with one smaller than it, so testing up to `Math.sqrt(n)` is enough.
- `break` stops testing as soon as one divisor is found.

#### Example: Solution 4: fixed average

```js
const temps = [21, 23, 19, 25];
let total = 0;
for (const t of temps) {
  total += t;
}
console.log(total / temps.length);
```

Expected output:

```text
22
```

- `for...of` cannot run past the end or forget the increment.

#### Example: Solution 5: parking fee

```js
function parkingFee(minutes) {
  const DAILY_MAX = 15;
  if (minutes <= 30) {
    return 0;
  }
  if (minutes > 24 * 60) {
    return Math.ceil(minutes / (24 * 60)) * DAILY_MAX;
  }
  const fee = Math.ceil(minutes / 60) * 2;
  return Math.min(fee, DAILY_MAX);
}
for (const m of [20, 31, 150, 600, 1500]) {
  console.log(`${String(m).padStart(4)} min: ${parkingFee(m).toFixed(2)}`);
}
```

Expected output:

```text
  20 min: 0.00
  31 min: 2.00
 150 min: 6.00
 600 min: 15.00
1500 min: 30.00
```

- `Math.ceil` rounds up, which implements "per started hour".
- 600 minutes = 10 hours = 20.00, capped at 15.00. 1500 minutes is just over one day, so two started days are charged.
