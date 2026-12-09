MODULE = {
    "n": 3,
    "title": "Operators and Expressions",
    "description": "Combine values with arithmetic, assignment, comparison, logical and "
    "membership operators and learn how Python decides the order of evaluation.",
    "concepts_description": "Arithmetic and assignment operators with precedence, then "
    "comparison, logical and membership operators.",
    "concepts": [
        {
            "slug": "arithmetic-and-precedence",
            "title": "Arithmetic operators and precedence",
            "minutes": 25,
            "body": r'''
## Learning objectives

- use the arithmetic operators, including floor division, modulo and exponentiation,
- predict the result of an expression using operator precedence,
- use augmented assignment and a few helpful built-in functions.

## An expression is code that produces a value

`3 + 4` is an **expression**. Python evaluates it and gives back 7. Expressions are built from
**operands** (values or variables) joined by **operators**.

## The arithmetic operators

| Operator | Meaning | Example | Result |
|----------|---------|---------|--------|
| `+` | addition | `7 + 2` | `9` |
| `-` | subtraction | `7 - 2` | `5` |
| `*` | multiplication | `7 * 2` | `14` |
| `/` | true division (always a float) | `7 / 2` | `3.5` |
| `//` | floor division | `7 // 2` | `3` |
| `%` | modulo (remainder) | `7 % 2` | `1` |
| `**` | exponentiation | `7 ** 2` | `49` |

```python
print(7 + 2, 7 - 2, 7 * 2)
print(7 / 2, 7 // 2, 7 % 2, 7 ** 2)
print(8 / 2)
print(-7 // 2, -7 % 2)
```

Output:

```text
9 5 14
3.5 3 1 49
4.0
-4 1
```

Two details to remember:

- `/` always returns a float, even when the division is exact (`8 / 2` is `4.0`).
- `//` rounds **down** toward negative infinity, so `-7 // 2` is `-4`, and `%` is chosen so
  that `(a // b) * b + a % b == a`.

## Useful uses of `%` and `//`

```python
total_minutes = 135
hours = total_minutes // 60
minutes = total_minutes % 60
print(f"{hours} h {minutes} min")

number = 14
print("even" if number % 2 == 0 else "odd")
```

Output:

```text
2 h 15 min
even
```

`n % 2 == 0` is the standard test for an even number.

## Precedence: who goes first?

When an expression has several operators, Python follows precedence rules, from highest to
lowest:

1. parentheses `( )`
2. exponentiation `**` (right to left)
3. unary minus `-x`
4. `*`, `/`, `//`, `%` (left to right)
5. `+`, `-` (left to right)

```python
print(2 + 3 * 4)
print((2 + 3) * 4)
print(2 ** 3 ** 2)
print(-2 ** 2)
print(10 - 4 - 3)
```

Output:

```text
14
20
512
-4
3
```

`2 ** 3 ** 2` is `2 ** (3 ** 2)` = 512 because `**` groups right to left. `-2 ** 2` is
`-(2 ** 2)`. When in doubt, add parentheses: they cost nothing and make the intent clear.

## Augmented assignment

```python
count = 10
count += 5
count -= 3
count *= 2
count //= 4
count **= 2
print(count)
```

Output:

```text
36
```

Step by step: 10, 15, 12, 24, 6, then 36.

## Handy built-ins

```python
print(abs(-9), round(3.14159, 2), pow(2, 10))
print(divmod(17, 5))
print(min(4, 9, 2), max(4, 9, 2), sum([1, 2, 3]))
```

Output:

```text
9 3.14 1024
(3, 2)
2 9 6
```

`divmod(a, b)` returns the quotient and remainder together.

## Floating point caution

```python
print(0.1 + 0.2)
print(round(0.1 + 0.2, 2))
print(abs((0.1 + 0.2) - 0.3) < 1e-9)
```

Output:

```text
0.30000000000000004
0.3
True
```

Do not compare floats with `==` when they come from arithmetic. Compare with a small tolerance
or use `math.isclose`.

## Summary

- `/` gives a float, `//` floors, `%` gives the remainder, `**` raises to a power.
- Parentheses override precedence; `**` binds tighter than `*` and `+`.
- Augmented assignment (`+=`, `-=` and so on) updates a variable.
- Floats are approximate, so avoid `==` on computed decimals.
''',
        },
        {
            "slug": "comparison-logical-membership",
            "title": "Comparison, logical and membership operators",
            "minutes": 25,
            "body": r'''
## Learning objectives

- compare values with `==`, `!=`, `<`, `>`, `<=` and `>=`,
- combine conditions with `and`, `or` and `not`,
- use `in`, `not in` and the identity operator `is` correctly.

## Comparison operators

Comparison operators return a boolean:

```python
a = 12
b = 20
print(a == b, a != b)
print(a < b, a > b)
print(a <= 12, b >= 21)
```

Output:

```text
False True
True False
True False
```

Be careful: `=` assigns, `==` compares. Writing `if a = 5:` is a syntax error.

Python lets you **chain** comparisons, which reads like mathematics:

```python
age = 25
print(18 <= age < 30)
print(1 < 5 < 3)
```

Output:

```text
True
False
```

Strings compare alphabetically by character code, so `"apple" < "banana"` is `True`, and
upper-case letters sort before lower-case: `"Z" < "a"` is `True`.

## Logical operators

| Operator | Meaning |
|----------|---------|
| `and` | true only if both sides are true |
| `or` | true if at least one side is true |
| `not` | reverses true and false |

```python
age = 20
has_id = True
print(age >= 18 and has_id)
print(age < 18 or has_id)
print(not has_id)
```

Output:

```text
True
True
False
```

Precedence among them: `not`, then `and`, then `or`. Use parentheses to be explicit:
`(a or b) and c`.

### Short-circuit evaluation

`and` and `or` stop as soon as the answer is known, and they return one of their operands, not
always a pure `True` or `False`:

```python
print(0 and 5)
print(3 and 5)
print("" or "default")
print("name" or "default")

values = []
print(len(values) > 0 and values[0] > 10)
```

Output:

```text
0
5
default
name
False
```

The last line is safe because `values[0]` is never evaluated when the list is empty. Programmers
often use `x or default` to supply a fallback for an empty value.

## Membership operators

`in` and `not in` test whether a value is inside a string or a collection:

```python
print("py" in "python")
print("z" not in "python")
print(3 in [1, 2, 3])
print("b" in {"a": 1, "b": 2})
```

Output:

```text
True
True
True
True
```

For a dictionary, `in` tests the **keys**.

## Identity: `is` versus `==`

`==` asks "do these have the same value?". `is` asks "are these the very same object?".

```python
x = [1, 2]
y = [1, 2]
z = x
print(x == y, x is y, x is z)

value = None
print(value is None)
```

Output:

```text
True False True
True
```

Use `is` (and `is not`) almost only for `None`: `if value is None:`.

## Summary

- Comparisons return booleans and can be chained: `0 < x < 10`.
- `and`, `or` and `not` combine conditions; `and`/`or` short-circuit and return an operand.
- `in` checks membership; `is` checks identity and is mainly for `None`.
- Use parentheses to make mixed conditions unambiguous.
''',
        },
    ],
    "exercises": {
        "minutes": 40,
        "body": r'''
## Exercises

**1. Clock.** Given `seconds = 5000`, print how many whole hours, minutes and seconds that is in
the form `1 h 23 m 20 s`.

**2. Even or odd.** For `n = 27`, print `odd` or `even` using the modulo operator and a
conditional expression.

**3. Precedence.** Predict the value of `2 + 3 * 4 ** 2 / 8 - 1`, then check it.

**4. Average.** Compute and print the average of the marks `72`, `85` and `90` rounded to one
decimal place.

**5. Leap year test.** Given `year = 2024`, print `True` if it is a leap year: divisible by 4,
and either not divisible by 100 or divisible by 400. Use one boolean expression.

**6. Valid score.** For `score = 73`, print whether the score is between 0 and 100 inclusive
using a chained comparison.

**7. Safe check.** For `items = []`, print `True` only if the list is not empty and its first
item is greater than 10, without causing an error.

**8. Membership.** For `vowels = "aeiou"` and `letter = "E"`, print whether the letter, in lower
case, is a vowel.

## Solutions

**1.**

```python
seconds = 5000
hours = seconds // 3600
minutes = (seconds % 3600) // 60
secs = seconds % 60
print(f"{hours} h {minutes} m {secs} s")
```

Output: `1 h 23 m 20 s`.

**2.**

```python
n = 27
print("even" if n % 2 == 0 else "odd")
```

Output: `odd`.

**3.** `**` first: `4 ** 2` is 16; then `3 * 16` is 48 and `48 / 8` is 6.0; then `2 + 6.0 - 1` is
`7.0`.

```python
print(2 + 3 * 4 ** 2 / 8 - 1)
```

**4.**

```python
marks = [72, 85, 90]
average = sum(marks) / len(marks)
print(round(average, 1))
```

Output: `82.3`.

**5.**

```python
year = 2024
print(year % 4 == 0 and (year % 100 != 0 or year % 400 == 0))
```

Output: `True`.

**6.**

```python
score = 73
print(0 <= score <= 100)
```

Output: `True`.

**7.**

```python
items = []
print(len(items) > 0 and items[0] > 10)
```

Output: `False`. The second part is skipped because the first is false (short-circuit).

**8.**

```python
vowels = "aeiou"
letter = "E"
print(letter.lower() in vowels)
```

Output: `True`.
''',
    },
    "quiz": {
        "minutes": 15,
        "body": r'''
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
''',
    },
    "cheatsheet": {
        "title": "Operators and Expressions - quick reference",
        "blocks": [
            ("h", "Arithmetic"),
            ("c", "+  -  *      add, subtract, multiply\n/            true division (always float)   7 / 2 -> 3.5\n//           floor division                 7 // 2 -> 3, -7 // 2 -> -4\n%            remainder                      7 % 2 -> 1\n**           power                          2 ** 3 -> 8"),
            ("h", "Precedence (high to low)"),
            ("p", "( )   then   **   then   unary -   then   * / // %   then   + -   then   comparisons   then   not   then   and   then   or"),
            ("h", "Augmented assignment"),
            ("c", "x += 1   x -= 1   x *= 2   x //= 3   x %= 4   x **= 2"),
            ("h", "Comparison and logic"),
            ("c", "==  !=  <  >  <=  >=        18 <= age < 30   (chained)\nand  or  not                  short-circuit, return an operand\nin  not in                    membership (dict: keys)\nis  is not                    identity; use for None"),
            ("h", "Handy built-ins"),
            ("c", "abs(-9)  round(3.14159, 2)  pow(2, 10)  divmod(17, 5)\nmin(...)  max(...)  sum([...])"),
            ("h", "Tips"),
            ("b", "= assigns, == compares."),
            ("b", "Even test: n % 2 == 0. Use parentheses when mixing and/or."),
            ("b", "Do not compare computed floats with ==; use a tolerance or math.isclose."),
        ],
    },
    "reading": {
        "title": "Python Language Reference: Expressions and operator precedence (python.org)",
        "url": "https://docs.python.org/3/reference/expressions.html#operator-precedence",
        "note": "The language reference lists every operator in order of precedence. It is "
        "dense, so use it as a lookup table rather than reading it end to end.",
    },
}
