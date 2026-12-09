## Knowledge check

1. Which type would you use for a person's age?
2. Which type would you use for a price such as 19.99?
3. What is the value of `7 / 2` in Java?
4. What does the keyword `final` do to a variable?
5. What is the difference between `'A'` and `"A"`?
6. What happens when you add 1 to `Integer.MAX_VALUE`?
7. What does `(int) 9.7` give?
8. Which of these is a valid variable name: `2fast`, `total_price`, `class`?
9. What does `var x = 5;` infer for the type of `x`?

## Answer key

1. `int` (or `byte`/`short` if you want to save space, but `int` is the normal choice).
2. `double`.
3. `3`, because integer division drops the remainder.
4. It makes the variable a constant: it cannot be assigned a second time.
5. `'A'` is a single `char`; `"A"` is a `String` with one character.
6. It overflows and wraps around to `-2147483648`.
7. `9` (the decimals are cut off).
8. `total_price`. `2fast` starts with a digit and `class` is a reserved word.
9. `int`.
