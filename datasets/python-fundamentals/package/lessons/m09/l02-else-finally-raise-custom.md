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
