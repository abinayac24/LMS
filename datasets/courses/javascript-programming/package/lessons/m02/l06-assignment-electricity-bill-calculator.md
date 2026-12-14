## Learning objectives

- convert string inputs explicitly with `Number(...)` before performing arithmetic,
- compute progressive tiered pricing cleanly using `Math.min` and `Math.max`,
- format currency values to two decimal places with `.toFixed(2)` and apply numeric operators and the ternary operator in one program.

## Design notes and edge cases

Meter readings arrive as strings from web forms or CSV files, so never rely on implicit `+` coercion when adding or subtracting. Check your tier logic mentally on boundary usages (`0`, `100`, `300`, `422` units) to confirm no tier ever becomes negative, and compare your formatted output line by line against the reference run.

## Assignment: Electricity bill calculator

Readings arrive as strings (as they would from a form). Compute an electricity bill with tiered prices and print a clear statement.

### Requirements

1. Start from `const previousReading = "12450"` and `const currentReading = "12872"` (strings) and convert them explicitly.
2. Units used = current - previous. Tier prices: first 100 units at 0.12, next 200 at 0.15, everything above 300 at 0.20.
3. Add a fixed service charge of 4.50 and 5% tax on the total of energy plus service charge.
4. Print each tier's units and cost, the subtotal, tax and total with two decimals.
5. Print a final line `Usage level: high` if units exceed 400, otherwise `Usage level: normal`, using the ternary operator.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct explicit conversion of inputs | 15 |
| Correct tier calculation | 30 |
| Correct service charge, tax and total | 20 |
| Clear formatted output with two decimals | 20 |
| Ternary usage line and code readability | 15 |

### Hints

- `Math.min(units, 100)` gives the units in tier 1.
- `Math.max(0, Math.min(units - 100, 200))` gives tier 2 units.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Electricity bill reference solution

```js
const previousReading = "12450";
const currentReading = "12872";
const SERVICE_CHARGE = 4.5;
const TAX_RATE = 0.05;

const units = Number(currentReading) - Number(previousReading);
const tier1 = Math.min(units, 100);
const tier2 = Math.max(0, Math.min(units - 100, 200));
const tier3 = Math.max(0, units - 300);

const cost1 = tier1 * 0.12;
const cost2 = tier2 * 0.15;
const cost3 = tier3 * 0.2;
const subtotal = cost1 + cost2 + cost3 + SERVICE_CHARGE;
const tax = subtotal * TAX_RATE;

console.log(`Units used: ${units}`);
console.log(`Tier 1: ${tier1} units = ${cost1.toFixed(2)}`);
console.log(`Tier 2: ${tier2} units = ${cost2.toFixed(2)}`);
console.log(`Tier 3: ${tier3} units = ${cost3.toFixed(2)}`);
console.log(`Service charge: ${SERVICE_CHARGE.toFixed(2)}`);
console.log(`Subtotal: ${subtotal.toFixed(2)}`);
console.log(`Tax (5%): ${tax.toFixed(2)}`);
console.log(`Total: ${(subtotal + tax).toFixed(2)}`);
console.log(`Usage level: ${units > 400 ? "high" : "normal"}`);
```

Expected output:

```text
Units used: 422
Tier 1: 100 units = 12.00
Tier 2: 200 units = 30.00
Tier 3: 122 units = 24.40
Service charge: 4.50
Subtotal: 70.90
Tax (5%): 3.55
Total: 74.45
Usage level: high
```

- `Math.min`/`Math.max` clamp each tier so negative units never appear for small usages.
- 12 + 30 + 24.4 + 4.5 = 70.9; 5% is 3.545, displayed as 3.55 (stored as 3.5450000000000004); the total 74.445 is
  displayed as 74.45.
