## Learning objectives

- nest conditions and know when to flatten them,
- write a one-line conditional expression,
- use the `match` statement (Python 3.10 or newer) for multi-way choices.

## Nested conditions

An `if` can sit inside another `if`:

```python
age = 22
has_licence = True
if age >= 18:
    if has_licence:
        print("You may drive")
    else:
        print("Get a licence first")
else:
    print("Too young to drive")
```

Output:

```text
You may drive
```

Deep nesting is hard to read. Often you can flatten it with `and`:

```python
age = 22
has_licence = True
if age >= 18 and has_licence:
    print("You may drive")
elif age >= 18:
    print("Get a licence first")
else:
    print("Too young to drive")
```

Output:

```text
You may drive
```

## Guard clauses

A common pattern is to handle the unusual case first and leave the main path unindented:

```python
def describe(number):
    if number < 0:
        return "negative"
    if number == 0:
        return "zero"
    return "positive"


print(describe(-4), describe(0), describe(9))
```

Output:

```text
negative zero positive
```

(Functions are covered fully in Module 6; here `return` simply ends the function with a value.)

## Conditional expressions

For a simple either/or value you can use a **conditional expression**:

```python
age = 20
status = "adult" if age >= 18 else "minor"
print(status)

n = 7
print("even" if n % 2 == 0 else "odd")
```

Output:

```text
adult
odd
```

The form is `value_if_true if condition else value_if_false`. Use it only for short, clear
choices. For anything longer, a normal `if` block is easier to read.

## The match statement

Since Python 3.10 you can compare one value against several patterns with `match`:

```python
command = "stop"
match command:
    case "start":
        print("Starting")
    case "stop":
        print("Stopping")
    case "pause" | "wait":
        print("Pausing")
    case _:
        print("Unknown command")
```

Output:

```text
Stopping
```

- Each `case` is checked in order and the first match runs.
- `|` lets a case match any of several values.
- `_` is the wildcard that matches anything, like a final `else`.

`match` can also unpack sequences and test a condition with `if` (a *guard*):

```python
point = (0, 5)
match point:
    case (0, 0):
        print("origin")
    case (0, y):
        print(f"on the y-axis at {y}")
    case (x, 0):
        print(f"on the x-axis at {x}")
    case (x, y) if x == y:
        print("on the diagonal")
    case _:
        print("somewhere else")
```

Output:

```text
on the y-axis at 5
```

For simple value choices, `if/elif` is perfectly fine. Reach for `match` when you are choosing
between many shapes of data or many exact values.

## Summary

- Flatten nested `if` statements with `and`, `elif` or guard clauses.
- `a if condition else b` picks one of two values in a single line.
- `match`/`case` (3.10+) selects among patterns; `_` matches anything.
