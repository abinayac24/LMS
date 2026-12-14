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
