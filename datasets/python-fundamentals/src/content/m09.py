MODULE = {
    "n": 9,
    "title": "Exception Handling",
    "description": "Understand Python errors and handle them with try, except, else and "
    "finally; raise your own exceptions and define custom exception classes.",
    "concepts_description": "Reading errors and catching them with try/except, then else, "
    "finally, raise and custom exceptions.",
    "concepts": [
        {
            "slug": "errors-and-try-except",
            "title": "Errors and try/except",
            "minutes": 30,
            "body": r'''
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
''',
        },
        {
            "slug": "else-finally-raise-custom",
            "title": "else, finally, raise and custom exceptions",
            "minutes": 30,
            "body": r'''
## Learning objectives

- use `else` and `finally` with `try`,
- raise exceptions yourself with `raise`,
- define and use a custom exception class.

## The full try statement

```python
def read_ratio(a, b):
    try:
        result = a / b
    except ZeroDivisionError:
        print("Cannot divide by zero")
        return None
    else:
        print("Division worked")
        return result
    finally:
        print("Done with", a, "and", b)


print(read_ratio(8, 2))
print(read_ratio(1, 0))
```

Output:

```text
Division worked
Done with 8 and 2
4.0
Cannot divide by zero
Done with 1 and 0
None
```

- `try` holds the code that might fail.
- `except` runs if a matching exception occurred.
- `else` runs only if **no** exception occurred. Keep it for code that depends on the `try`
  succeeding, so the `try` block stays small.
- `finally` **always** runs, whether or not there was an error, even if the block returns. It is
  the place for clean-up such as closing a connection.

## Raising exceptions

Use `raise` to signal that something is wrong:

```python
def set_age(age):
    if not isinstance(age, int):
        raise TypeError("age must be an integer")
    if age < 0 or age > 150:
        raise ValueError("age must be between 0 and 150")
    return age


for value in (30, -5, "ten"):
    try:
        print("OK:", set_age(value))
    except (TypeError, ValueError) as error:
        print("Rejected:", error)
```

Output:

```text
OK: 30
Rejected: age must be between 0 and 150
Rejected: age must be an integer
```

Choose the built-in exception that describes the problem: `ValueError` for a bad value,
`TypeError` for a bad type, `KeyError` for a missing key.

## Re-raising and chaining

Inside an `except` block, a bare `raise` re-raises the same exception after you have, for
example, logged it. `raise NewError(...) from error` keeps the original as the cause:

```python
def load_port(text):
    try:
        return int(text)
    except ValueError as error:
        raise RuntimeError(f"Invalid port setting: {text!r}") from error


try:
    load_port("eighty")
except RuntimeError as error:
    print(error)
    print("Caused by:", type(error.__cause__).__name__)
```

Output:

```text
Invalid port setting: 'eighty'
Caused by: ValueError
```

## Custom exceptions

Define your own exception by inheriting from `Exception`. Custom exceptions make errors
meaningful in your domain and let callers catch exactly what they care about.

```python
class InsufficientFundsError(Exception):
    """Raised when a withdrawal is larger than the balance."""

    def __init__(self, balance, amount):
        self.balance = balance
        self.amount = amount
        super().__init__(f"Cannot withdraw {amount}; balance is {balance}")


class Account:
    def __init__(self, balance):
        self.balance = balance

    def withdraw(self, amount):
        if amount > self.balance:
            raise InsufficientFundsError(self.balance, amount)
        self.balance -= amount


account = Account(100)
try:
    account.withdraw(250)
except InsufficientFundsError as error:
    print(error)
    print("Short by", error.amount - error.balance)
```

Output:

```text
Cannot withdraw 250; balance is 100
Short by 150
```

## The exception hierarchy

Exceptions form a family tree. `except Exception` catches almost everything you would want to
handle; `except LookupError` catches both `KeyError` and `IndexError`; an `except ArithmeticError`
catches `ZeroDivisionError`. List more specific handlers before more general ones.

```python
try:
    [1, 2, 3][5]
except LookupError as error:
    print(type(error).__name__)
```

Output:

```text
IndexError
```

## Assertions

`assert condition, message` raises `AssertionError` if the condition is false. Use it for
checking your own assumptions while developing, not for validating user input.

```python
def average(numbers):
    assert len(numbers) > 0, "need at least one number"
    return sum(numbers) / len(numbers)


print(average([2, 4, 6]))
```

Output:

```text
4.0
```

## Summary

- `else` runs when nothing failed; `finally` always runs.
- `raise` signals an error; `raise ... from error` keeps the cause.
- Custom exceptions inherit from `Exception` and can carry extra data.
- Catch specific exceptions first and keep `try` blocks small.
''',
        },
    ],
    "exercises": {
        "minutes": 40,
        "body": r'''
## Exercises

**1. Safe conversion.** Write `to_int(text)` that returns the integer value of `text`, or
`None` if it is not a valid integer. Test it with `"42"`, `"4.5"` and `"abc"`.

**2. Safe division.** Write `divide(a, b)` that returns the quotient, or the string
`"undefined"` when `b` is zero.

**3. List access.** For `items = ["a", "b", "c"]` write `get_item(index)` that returns the item
or `"no such position"` for an invalid index.

**4. Dictionary lookup.** For `ages = {"Asha": 21, "Ravi": 22}` print the age of `"Meena"` using
`try`/`except KeyError`, with the message `Meena not found`.

**5. try/else/finally.** Write a function that tries to convert text to a float. If it works,
print `ok`; if not, print `bad value`; in every case print `checked`. Call it with `"3.5"` and
`"x"`.

**6. Validation.** Write `set_percentage(p)` that raises `ValueError` unless `0 <= p <= 100`,
and returns `p` otherwise. Show one valid and one invalid call (catch the error).

**7. Custom exception.** Define `OutOfStockError(Exception)`. Write `buy(stock, item)` that
raises it if the item's stock is 0. Call it with `{"pen": 0}` and catch the error to print
`Sorry, pen is out of stock`.

## Solutions

**1.**

```python
def to_int(text):
    try:
        return int(text)
    except ValueError:
        return None


print(to_int("42"), to_int("4.5"), to_int("abc"))
```

Output: `42 None None`.

**2.**

```python
def divide(a, b):
    try:
        return a / b
    except ZeroDivisionError:
        return "undefined"


print(divide(10, 4), divide(1, 0))
```

Output: `2.5 undefined`.

**3.**

```python
items = ["a", "b", "c"]


def get_item(index):
    try:
        return items[index]
    except IndexError:
        return "no such position"


print(get_item(1), get_item(7))
```

Output: `b no such position`.

**4.**

```python
ages = {"Asha": 21, "Ravi": 22}
try:
    print(ages["Meena"])
except KeyError:
    print("Meena not found")
```

Output: `Meena not found`.

**5.**

```python
def check_float(text):
    try:
        value = float(text)
    except ValueError:
        print("bad value")
    else:
        print("ok", value)
    finally:
        print("checked")


check_float("3.5")
check_float("x")
```

Output: `ok 3.5`, `checked`, `bad value`, `checked` (each on its own line).

**6.**

```python
def set_percentage(p):
    if not 0 <= p <= 100:
        raise ValueError("percentage must be between 0 and 100")
    return p


print(set_percentage(85))
try:
    set_percentage(140)
except ValueError as error:
    print("Error:", error)
```

Output: `85` then `Error: percentage must be between 0 and 100`.

**7.**

```python
class OutOfStockError(Exception):
    pass


def buy(stock, item):
    if stock.get(item, 0) == 0:
        raise OutOfStockError(item)
    stock[item] -= 1


try:
    buy({"pen": 0}, "pen")
except OutOfStockError as error:
    print(f"Sorry, {error} is out of stock")
```

Output: `Sorry, pen is out of stock`.
''',
    },
    "quiz": {
        "minutes": 15,
        "body": r'''
## Multiple choice

**Q1.** Which exception does `int("abc")` raise?

- A. `TypeError`
- B. `ValueError`
- C. `NameError`
- D. `KeyError`

**Q2.** Which block runs only when no exception occurred in the `try` block?

- A. `except`
- B. `else`
- C. `finally`
- D. `catch`

**Q3.** Which block always runs, whether or not an exception happened?

- A. `except`
- B. `else`
- C. `finally`
- D. `always`

**Q4.** Which statement raises an exception yourself?

- A. `throw ValueError("x")`
- B. `raise ValueError("x")`
- C. `error ValueError("x")`
- D. `except ValueError("x")`

**Q5.** What is the correct way to define a custom exception?

- A. `class MyError(Exception): pass`
- B. `def MyError(Exception): pass`
- C. `exception MyError: pass`
- D. `class MyError: raise`

**Q6.** What does `d["missing"]` raise when `d` is a dictionary without that key?

- A. `IndexError`
- B. `ValueError`
- C. `KeyError`
- D. `NameError`

## True or false

**Q7.** A bare `except:` is a good habit because it catches every possible problem. (True / False)

**Q8.** Code in a `finally` block runs even if the `try` block contains a `return`.
(True / False)

## Short answer

**Q9.** Write a `try`/`except` that prints `Not a number` when `int(text)` fails.

**Q10.** Why should a `try` block be as small as possible?

## Answer key

1. **B.** The type is right (a string) but the value is not a number.
2. **B.** `else`.
3. **C.** `finally`.
4. **B.** `raise`.
5. **A.** Inherit from `Exception`.
6. **C.** `KeyError`.
7. **False.** It hides bugs and even catches Ctrl+C; catch specific exceptions.
8. **True.** `finally` runs before the function actually returns.
9. ```python
   try:
       number = int(text)
   except ValueError:
       print("Not a number")
   ```
10. So that only the statement you expect to fail is protected; a larger block could hide
    unrelated errors behind the same handler.
''',
    },
    "cheatsheet": {
        "title": "Exception Handling - quick reference",
        "blocks": [
            ("h", "try statement"),
            ("c", "try:\n    risky()\nexcept ValueError as error:   # specific first\n    print(error)\nexcept (TypeError, KeyError):\n    ...\nelse:\n    ...   # only if no exception\nfinally:\n    ...   # always runs"),
            ("h", "Raising"),
            ("c", 'raise ValueError("age must be positive")\nraise RuntimeError("config invalid") from error\nraise   # inside except: re-raise the same error'),
            ("h", "Custom exception"),
            ("c", "class OutOfStockError(Exception):\n    pass"),
            ("h", "Common exceptions"),
            ("c", "ValueError  TypeError  KeyError  IndexError  NameError\nZeroDivisionError  FileNotFoundError  AttributeError"),
            ("h", "Good practice"),
            ("b", "Catch specific exceptions. Never use a bare except: with pass."),
            ("b", "Keep try blocks small; put dependent code in else."),
            ("b", "Use finally (or with) for clean-up."),
            ("b", "assert is for developer checks, not for user input."),
        ],
    },
    "reading": {
        "title": "Python Tutorial: Errors and Exceptions (python.org)",
        "url": "https://docs.python.org/3/tutorial/errors.html",
        "note": "The official tutorial chapter on errors and exceptions covers handling "
        "exceptions, raising them, exception chaining, user-defined exceptions and clean-up "
        "actions.",
    },
}
