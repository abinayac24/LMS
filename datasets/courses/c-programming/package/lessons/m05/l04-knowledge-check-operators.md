## Questions

1. What is the value of `9 / 2` and of `9 % 2`?
2. What is the difference between `=` and `==`?
3. What does short-circuit evaluation mean for `&&`?
4. How do you make `17 / 4` produce `4.25`?
5. What is the result of `2 + 3 * 4`?
6. What is the difference between `&` and `&&`?

## Answers

1. `4` and `1`.
2. `=` assigns a value; `==` compares two values.
3. If the left side is false, the right side is not evaluated because the result is already known.
4. Make one operand floating-point: `17 / 4.0` or `(double)17 / 4`.
5. `14`, because multiplication binds tighter than addition.
6. `&` is the bitwise AND of the bits of two integers; `&&` is the logical AND of two conditions.
