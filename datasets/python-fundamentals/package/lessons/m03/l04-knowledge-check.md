## Multiple choice

**Q1.** What is `17 // 5`?

- A. `3.4`
- B. `3`
- C. `4`
- D. `2`

**Q2.** What is `17 % 5`?

- A. `2`
- B. `3`
- C. `12`
- D. `3.4`

**Q3.** What is the value of `2 + 3 * 2`?

- A. `10`
- B. `8`
- C. `12`
- D. `7`

**Q4.** What does `print(10 / 5)` display?

- A. `2`
- B. `2.0`
- C. `2.5`
- D. `"2"`

**Q5.** Which expression is `True` when `x` is between 1 and 10 inclusive?

- A. `1 <= x <= 10`
- B. `x in 1..10`
- C. `1 <= x and <= 10`
- D. `x between 1 and 10`

**Q6.** What does `"" or "guest"` evaluate to?

- A. `""`
- B. `True`
- C. `"guest"`
- D. `False`

## True or false

**Q7.** `-3 // 2` is `-1`. (True / False)

**Q8.** `x is None` is the usual way to test whether `x` is `None`. (True / False)

## Short answer

**Q9.** Write a boolean expression that is true when `n` is divisible by both 3 and 5.

**Q10.** Why should you avoid `==` when comparing the results of floating-point arithmetic?

## Answer key

1. **B.** Floor division gives `3`.
2. **A.** The remainder is `2`.
3. **B.** Multiplication first: `3 * 2 = 6`, then `2 + 6 = 8`.
4. **B.** True division always returns a float: `2.0`.
5. **A.** Chained comparison.
6. **C.** The empty string is false, so `or` returns the second operand.
7. **False.** Floor division rounds down, so `-3 // 2` is `-2`.
8. **True.** `is` tests identity and `None` is a single object.
9. `n % 3 == 0 and n % 5 == 0` (or `n % 15 == 0`).
10. Floats are stored as binary approximations, so results such as `0.1 + 0.2` are not exactly
    `0.3`; compare with a tolerance instead.
