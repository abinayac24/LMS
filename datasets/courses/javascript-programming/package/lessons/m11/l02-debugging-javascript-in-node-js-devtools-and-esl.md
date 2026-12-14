## Learning objectives

By the end of this lesson you will be able to:

- apply a systematic debugging workflow: reproduce, narrow down, inspect state, fix, and add a regression check,
- use `console.table`, `console.time`, `debugger;` breakpoints, and Node `--inspect` / VS Code / Chrome DevTools,
- catch common bugs early using static analysis (`ESLint`) and consistent formatting (`Prettier`).

## Beyond `console.log`

While quick `console.log({ x, y })` prints (notice the `{ }` object shorthand that labels each variable automatically!) are handy, interactive debuggers let you pause on any line, step line-by-line, inspect the full call stack, and set **conditional breakpoints** (e.g., pause only when `i === 999` or `amount < 0`).

In Node.js:
- Insert `debugger;` or run `node --inspect-brk app.js`, then attach VS Code or open `chrome://inspect`.
- Use `console.table(rows)` to view arrays of objects cleanly, and `console.time("sort")` / `console.timeEnd("sort")` to measure hotspots.

## Real-world application and common mistakes

Professional teams wire **ESLint** (`eslint`) into CI and editors to catch unused variables, unreachable code, missing `await`s, and accidental `=` inside `if (a = b)` before code ever runs, while **Prettier** keeps formatting consistent across every contributor's editor. When debugging tricky state transitions, write down what you expect each variable to hold *before* stepping through the breakpoint — confirming or falsifying that prediction narrows the root cause in minutes instead of hours. Never debug by randomly editing five lines at once; change one assumption at a time and add a regression check once fixed. Keep stack traces readable by giving functions clear names rather than anonymous callbacks wherever possible, and inspect `err.stack` during debugging to pinpoint the exact failing call frame quickly without guessing.

#### Example: Structured debugging logs, assertions and defensive guards

```js
function computeAverage(scores) {
  if (!Array.isArray(scores)) {
    throw new TypeError("scores must be an array");
  }
  if (scores.length === 0) return null;
  let sum = 0;
  for (const s of scores) {
    if (typeof s !== "number" || Number.isNaN(s)) {
      throw new RangeError(`Invalid score value: ${s}`);
    }
    sum += s;
  }
  return Number((sum / scores.length).toFixed(2));
}

const cohorts = [
  { name: "Cohort A", scores: [80, 90, 85] },
  { name: "Cohort B", scores: [] },
  { name: "Cohort C", scores: [70, "bad"] },
];

for (const c of cohorts) {
  try {
    console.log(c.name, "-> avg:", computeAverage(c.scores));
  } catch (err) {
    console.log(c.name, "-> error:", `${err.name}: ${err.message}`);
  }
}
```

Expected output:

```text
Cohort A -> avg: 85
Cohort B -> avg: null
Cohort C -> error: RangeError: Invalid score value: bad
```

- Guarding preconditions at function boundaries turns silent `NaN` propagation into immediate, explicit `TypeError` / `RangeError` diagnostics.
