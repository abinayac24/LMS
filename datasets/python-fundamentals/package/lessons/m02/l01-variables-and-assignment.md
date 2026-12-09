## Learning objectives

- create variables with the assignment operator,
- choose valid and readable variable names,
- use `type()` to inspect a value and understand dynamic typing,
- assign several variables at once and swap two values.

## What is a variable?

A **variable** is a name that refers to a value stored in memory. You create one by assigning
with `=`:

```python
age = 21
city = "Chennai"
price = 99.5
is_member = True
print(age, city, price, is_member)
```

Output:

```text
21 Chennai 99.5 True
```

Read `age = 21` as "let the name `age` refer to the value 21". The equals sign is *assignment*,
not a mathematical statement. The right-hand side is evaluated first, then the name is bound to
the result.

## Naming rules

- Names may contain letters, digits and underscores, and cannot start with a digit.
- Names are case sensitive.
- Names cannot be Python keywords such as `if`, `for`, `class` or `True`.

The convention, from the style guide known as PEP 8, is `snake_case` for variables: lower-case
words joined by underscores, for example `total_marks` or `first_name`. Choose names that say
what the value means; `total_marks` is far clearer than `tm`. Constants (values that should not
change) are written in capitals by convention, such as `MAX_ATTEMPTS = 3`. Python does not stop
you from changing them; the capital letters are a promise to other programmers.

## Dynamic typing

Every value has a type, and the variable simply refers to it. You can ask with `type()`:

```python
x = 10
print(type(x))
x = "ten"
print(type(x))
```

Output:

```text
<class 'int'>
<class 'str'>
```

The same name `x` first referred to an integer and then to a string. That is legal, but
reusing one name for unrelated things makes programs hard to read, so avoid it.

## Updating a variable

A variable can be reassigned using its own old value:

```python
score = 10
score = score + 5
print(score)
score += 5
print(score)
```

Output:

```text
15
20
```

`score += 5` is shorthand for `score = score + 5`.

## Multiple assignment and swapping

```python
a, b, c = 1, 2, 3
x = y = 0
print(a, b, c, x, y)

first, second = "left", "right"
first, second = second, first
print(first, second)
```

Output:

```text
1 2 3 0 0
right left
```

Python evaluates the whole right-hand side before assigning, which is why swapping needs no
temporary variable.

## Common errors

Using a name before assigning it raises a `NameError`:

```text
print(total)
NameError: name 'total' is not defined
```

Check the spelling and the order of your statements.

## Summary

- A variable is a name for a value; `=` assigns.
- Use `snake_case` and meaningful names; constants use capitals.
- Values have types; names do not. `type(x)` shows the type of the value.
- `a, b = b, a` swaps two values.
