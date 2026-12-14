## Learning objectives

- tell syntax errors from exceptions and read a traceback,
- catch exceptions with `try` and `except`,
- handle specific exception types and use the exception object.

## Two kinds of errors

A **syntax error** means Python cannot understand the code, for example a missing colon. The
program does not start until it is fixed.

An **exception** is an error that happens while the program is running, even though the syntax
is fine. Left alone, an exception stops the program and prints a **traceback**:

```text
>>> 10 / 0
Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
ZeroDivisionError: division by zero
```

Read the traceback from the bottom: the last line names the exception type and message, and the
lines above show where it happened.

## Common exceptions

| Exception | Typical cause |
|-----------|---------------|
| `ValueError` | right type, unsuitable value: `int("abc")` |
| `TypeError` | wrong type: `"5" + 3` |
| `ZeroDivisionError` | dividing by zero |
| `IndexError` | list index out of range |
| `KeyError` | missing dictionary key |
| `NameError` | using an undefined name |
| `FileNotFoundError` | opening a file that does not exist |
| `AttributeError` | an object has no such attribute |

## try and except

Put risky code in a `try` block and say what to do in `except`:

```python
try:
    number = int("forty-two")
    print("You entered", number)
except ValueError:
    print("That is not a whole number")
print("The program continues")
```

Output:

```text
That is not a whole number
The program continues
```

If an exception occurs, Python jumps straight to the matching `except`. Lines after the error in
the `try` block are skipped. If no exception occurs, the `except` block is ignored.

## Catching specific exceptions

Catch the exceptions you expect, not everything:

```python
def safe_divide(a, b):
    try:
        return a / b
    except ZeroDivisionError:
        return None


print(safe_divide(10, 2))
print(safe_divide(1, 0))
```

Output:

```text
5.0
None
```

You can handle several types with separate `except` blocks, or group them:

```python
def convert(value):
    try:
        return int(value)
    except (ValueError, TypeError):
        return -1


print(convert("12"), convert("x"), convert(None))
```

Output:

```text
12 -1 -1
```

## The exception object

`as name` gives you the exception so you can show its message:

```python
data = {"name": "Asha"}
try:
    print(data["age"])
except KeyError as error:
    print("Missing key:", error)

items = [1, 2, 3]
try:
    print(items[10])
except IndexError as error:
    print("Problem:", error)
```

Output:

```text
Missing key: 'age'
Problem: list index out of range
```

## Never hide errors

A bare `except:` catches everything, including mistakes you did not expect and even Ctrl+C. It
hides bugs:

```text
try:
    risky()
except:          # avoid this
    pass
```

If you must catch broadly, catch `Exception` (not a bare `except`), and at least log or print
the problem. Handle the specific cases you can recover from and let the rest surface.

## A realistic example: asking until the input is valid

```python
answers = ["abc", "-5", "42"]
position = 0
while True:
    text = answers[position]
    position += 1
    try:
        age = int(text)
        if age < 0:
            raise ValueError("age cannot be negative")
        break
    except ValueError as error:
        print(f"Invalid ({error}). Try again.")
print("Age accepted:", age)
```

Output:

```text
Invalid (invalid literal for int() with base 10: 'abc'). Try again.
Invalid (age cannot be negative). Try again.
Age accepted: 42
```

(Here the list `answers` stands in for repeated calls to `input()`.)

## Summary

- Syntax errors stop the program from starting; exceptions happen while it runs.
- `try`/`except` handles exceptions; use specific exception types.
- `except SomeError as error` gives access to the message.
- Do not use a bare `except:` or silently ignore errors.
