## Learning objectives

- convert between types with `int()`, `float()`, `str()` and `bool()`,
- recognise which values count as false,
- read text from the user with `input()` and convert it.

## Converting types

Python does not guess when you mix text and numbers. Convert explicitly:

```python
print(int("42") + 8)
print(float("3.5") * 2)
print(str(100) + " points")
print(int(7.9))
print(round(7.9))
```

Output:

```text
50
7.0
100 points
7
8
```

- `int(7.9)` *truncates* toward zero, giving 7; `round(7.9)` rounds to 8.
- `"5" + 3` raises a `TypeError` because Python will not add text to a number.
- `int("abc")` raises a `ValueError` because the text is not a number.

## Truthiness

When a value is used in a condition, Python treats these as **false**: `False`, `None`, the
number `0` (and `0.0`), the empty string `""`, and empty collections such as `[]`. Almost
everything else is true. `bool()` shows how Python sees a value:

```python
print(bool(0), bool(1), bool(-5))
print(bool(""), bool("False"))
print(bool([]), bool([0]))
print(bool(None))
```

Output:

```text
False True True
False True
False True
False
```

Note that the string `"False"` is true, because it is not empty.

## Reading input

`input(prompt)` pauses the program, shows the prompt and returns what the user typed as a
**string**, even if they typed digits. Convert it if you need a number:

```text
name = input("Your name: ")
age = int(input("Your age: "))
print(f"{name} will be {age + 1} next year")
```

A sample run, where the user types `Meena` and `19`:

```text
Your name: Meena
Your age: 19
Meena will be 20 next year
```

If the user types something that is not a whole number at the age prompt, `int()` raises a
`ValueError`. Module 9 shows how to handle that gracefully.

## Checking a type

```python
value = 3.0
print(type(value) is float)
print(isinstance(value, float))
print(isinstance(True, int))
```

Output:

```text
True
True
True
```

`isinstance` is the preferred check. The last line shows that `bool` is a subtype of `int`:
`True` behaves like 1 and `False` like 0 in arithmetic.

## Summary

- Convert explicitly with `int()`, `float()`, `str()` and `bool()`.
- `input()` always returns a string.
- Zero, empty text, empty collections and `None` are false; most other values are true.
- Use `isinstance(value, type)` to test types.
