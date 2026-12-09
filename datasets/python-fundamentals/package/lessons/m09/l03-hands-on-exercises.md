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
