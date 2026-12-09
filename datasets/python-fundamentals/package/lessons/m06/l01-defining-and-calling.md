## Learning objectives

- define a function with `def` and call it,
- pass information in with parameters and get results back with `return`,
- document a function with a docstring.

## Why functions?

A **function** is a named, reusable block of code. Functions let you write something once and
use it many times, give pieces of a program a clear name, and test small parts on their own. You
have already used built-in functions such as `print`, `len` and `range`.

## Defining a function

```python
def greet():
    print("Hello from a function")


greet()
greet()
```

Output:

```text
Hello from a function
Hello from a function
```

`def` starts the definition, followed by the name, parentheses and a colon. The indented lines
are the **body**. Defining a function does not run it; calling `greet()` does.

## Parameters and arguments

Parameters are names the function uses for the values passed in. The values you pass when you
call it are **arguments**.

```python
def greet_person(name):
    print(f"Hello, {name}!")


greet_person("Asha")
greet_person("Ravi")
```

Output:

```text
Hello, Asha!
Hello, Ravi!
```

## Returning a value

`print` shows something on the screen; `return` hands a value back to the caller so it can be
stored or used in a larger expression.

```python
def square(number):
    return number * number


result = square(7)
print(result)
print(square(3) + square(4))
```

Output:

```text
49
25
```

`return` ends the function immediately. A function with no `return` gives back `None`.

```python
def no_result():
    x = 1


print(no_result())
```

Output:

```text
None
```

## Returning several values

A function can return several values separated by commas. Python packs them into a tuple, and
you can unpack them:

```python
def min_max(values):
    return min(values), max(values)


lowest, highest = min_max([4, 9, 1, 7])
print(lowest, highest)
```

Output:

```text
1 9
```

## A realistic example

```python
def average(numbers):
    """Return the mean of a non-empty list of numbers."""
    return sum(numbers) / len(numbers)


def grade(mark):
    """Return a letter grade for a mark from 0 to 100."""
    if mark >= 75:
        return "A"
    if mark >= 50:
        return "B"
    return "C"


marks = [82, 64, 91, 45]
mean = average(marks)
print(f"Average {mean:.2f} -> grade {grade(mean)}")
```

Output:

```text
Average 70.50 -> grade B
```

The text in triple quotes right after the `def` line is a **docstring**. It documents what the
function does and is shown by `help(average)`.

## Good habits

- Give functions verb-style names in `snake_case`: `calculate_total`, `is_even`.
- Keep each function focused on one job.
- Prefer `return` over `print` inside functions so results can be reused and tested.
- Define a function before the line that calls it runs.

## Summary

- `def name(parameters):` defines; `name(arguments)` calls.
- `return` gives a value back and ends the function; no `return` means `None`.
- Return several values as a tuple and unpack them.
- Add a docstring to explain the purpose.
