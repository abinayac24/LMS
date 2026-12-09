## Knowledge check

1. What must the condition inside `if (...)` be?
2. If `marks` is 95, which branch of an `if (marks >= 90) ... else if (marks >= 80)` chain runs?
3. What happens in a classic `switch` if you forget `break`?
4. What does `int r = (5 > 3) ? 10 : 20;` assign to `r`?
5. Which method should you use to compare the contents of two strings?
6. Why use braces even for a one-line `if`?
7. In the arrow form `case "SAT", "SUN" -> ...`, what does the comma mean?

## Answer key

1. A `boolean` expression.
2. Only the first one (`marks >= 90`); the others are skipped.
3. Execution falls through into the next case.
4. `10`.
5. `equals` (or `equalsIgnoreCase`).
6. Without braces only the next statement belongs to the `if`, so adding a second line later silently changes the logic.
7. It lists several values that share the same result.
