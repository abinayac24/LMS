## Questions

1. Which values count as false in a C condition?
2. What is wrong with `if (x > 5);`?
3. What happens in a `switch` when a `case` has no `break`?
4. Can you `switch` on a string?
5. What does `(a > b) ? a : b` produce?
6. Why is `if (name == "Ravi")` wrong for strings?

## Answers

1. Only zero (including `0.0`, `'\0'` and a null pointer). Everything else is true.
2. The semicolon is an empty body, so the following block always runs.
3. Execution continues into the next case (fall-through).
4. No. The expression must be an integer type, including `char` and `enum`.
5. The larger of `a` and `b`.
6. `==` compares the two addresses, not the characters. Use `strcmp`.
