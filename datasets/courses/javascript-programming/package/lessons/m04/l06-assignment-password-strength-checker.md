## Learning objectives

- decompose validation rules into small, pure, single-purpose predicate functions,
- pass functions inside an array and invoke them dynamically as callbacks,
- keep business logic isolated from console output and global mutable state.

## Design notes and testing checklist

Each predicate (`hasMinLength`, `hasUpper`, `hasLower`, `hasDigit`, `hasSymbol`) should depend strictly on its arguments and return a boolean. Test boundary cases explicitly: short passwords, lowercase-only passwords, passwords missing symbols, and short passwords containing symbols/digits so you confirm each rule contributes accurately to the 0–5 score.

## Assignment: Password strength checker

Write a password strength checker built from small pure functions, and print a report for a list of sample passwords.

### Requirements

1. Write separate predicate functions: `hasMinLength(pw, min = 8)`, `hasUpper(pw)`, `hasLower(pw)`, `hasDigit(pw)`, `hasSymbol(pw)` (any character that is not a letter or digit).
2. Write `score(pw)` that returns the number of passed checks (0-5) using an array of the predicate functions (callbacks).
3. Write `label(score)`: 0-2 weak, 3-4 medium, 5 strong.
4. Print one line per password with the password masked as its first character followed by `*` for the rest, its score and label.
5. Use no global mutable state; every function except the final printing loop must be pure.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Correct predicate functions | 30 |
| score uses an array of functions | 20 |
| Correct labels and masking | 20 |
| Pure functions, no global state | 15 |
| Naming and readability | 15 |

### Hints

- Loop over the characters with `for...of` and compare with `ch >= "A" && ch <= "Z"`.
- `pw[0] + "*".repeat(pw.length - 1)` masks a password.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Password checker reference solution

```js
const isUpper = (ch) => ch >= "A" && ch <= "Z";
const isLower = (ch) => ch >= "a" && ch <= "z";
const isDigit = (ch) => ch >= "0" && ch <= "9";

function hasAny(pw, test) {
  for (const ch of pw) {
    if (test(ch)) return true;
  }
  return false;
}
const hasMinLength = (pw, min = 8) => pw.length >= min;
const hasUpper = (pw) => hasAny(pw, isUpper);
const hasLower = (pw) => hasAny(pw, isLower);
const hasDigit = (pw) => hasAny(pw, isDigit);
const hasSymbol = (pw) => hasAny(pw, (ch) => !isUpper(ch) && !isLower(ch) && !isDigit(ch));

const CHECKS = [hasMinLength, hasUpper, hasLower, hasDigit, hasSymbol];

function score(pw) {
  let passed = 0;
  for (const check of CHECKS) {
    if (check(pw)) passed++;
  }
  return passed;
}
function label(points) {
  if (points <= 2) return "weak";
  if (points <= 4) return "medium";
  return "strong";
}
const mask = (pw) => pw[0] + "*".repeat(pw.length - 1);

for (const pw of ["abc", "password1", "Password1", "Pa$$word2026", "SHORT!1"]) {
  const points = score(pw);
  console.log(`${mask(pw).padEnd(14)} ${points}/5 ${label(points)}`);
}
```

Expected output:

```text
a**            1/5 weak
p********      3/5 medium
P********      4/5 medium
P***********   5/5 strong
S******        3/5 medium
```

- `hasAny` is a higher-order helper: each `has...` predicate passes it a different character test.
- `CHECKS` is an array of functions; `score` calls each one as a callback.
- `hasMinLength` is called by `score` with one argument, so the default `min = 8` applies.
- "SHORT!1" passes upper, digit and symbol: 3 points.
