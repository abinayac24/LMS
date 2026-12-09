## Multiple choice

**Q1.** Which keyword adds an extra condition after an `if`?

- A. `elseif`
- B. `elif`
- C. `else if`
- D. `otherwise`

**Q2.** What is printed?

```text
x = 5
if x > 3:
    print("A")
elif x > 1:
    print("B")
else:
    print("C")
```

- A. `A`
- B. `B`
- C. `A` and `B`
- D. `C`

**Q3.** Which symbol ends the first line of an `if` statement?

- A. `;`
- B. `{`
- C. `:`
- D. `then`

**Q4.** What does `"yes" if 4 > 9 else "no"` evaluate to?

- A. `"yes"`
- B. `"no"`
- C. `True`
- D. an error

**Q5.** In a `match` statement, which pattern matches anything?

- A. `case *:`
- B. `case any:`
- C. `case _:`
- D. `case else:`

**Q6.** Which condition is true for a value of `0`?

- A. `if 0:`
- B. `if not 0:`
- C. `if 0 == 1:`
- D. `if 0 is None:`

## True or false

**Q7.** If several `elif` conditions are true, all of their blocks run. (True / False)

**Q8.** `if x == 1 or 2:` correctly tests whether `x` is 1 or 2. (True / False)

## Short answer

**Q9.** Write an `if/else` that prints `pass` when `score` is 40 or more and `fail` otherwise.

**Q10.** Why does the order of `elif` tests matter in a grading program?

## Answer key

1. **B.** `elif`.
2. **A.** `5 > 3` is true, so only the first block runs.
3. **C.** A colon.
4. **B.** The condition is false, so the value after `else` is used.
5. **C.** `_` is the wildcard pattern.
6. **B.** `not 0` is `True`.
7. **False.** Only the first true branch runs.
8. **False.** `2` is always true, so the condition is always true. Write `x == 1 or x == 2`,
   or `x in (1, 2)`.
9. ```python
   if score >= 40:
       print("pass")
   else:
       print("fail")
   ```
10. The conditions are tested from the top and the first true one wins, so a loose test placed
    first (for example `marks >= 40`) would hide the stricter tests below it.
