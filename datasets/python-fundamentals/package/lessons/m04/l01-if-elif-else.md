## Learning objectives

- write `if`, `if/else` and `if/elif/else` statements,
- use comparison and logical operators in conditions,
- avoid the most common beginner mistakes with conditions.

## Making a decision

A **conditional statement** runs a block of code only when a condition is true. The condition is
any expression Python can treat as true or false (see truthiness in Module 2).

```python
temperature = 34
if temperature > 30:
    print("It is hot today")
print("Have a good day")
```

Output:

```text
It is hot today
Have a good day
```

The block after `if` is indented. The last line is not indented, so it always runs.

## if / else

`else` provides the alternative when the condition is false:

```python
age = 16
if age >= 18:
    print("You can vote")
else:
    print("You cannot vote yet")
```

Output:

```text
You cannot vote yet
```

Exactly one of the two blocks runs.

## if / elif / else

Use `elif` ("else if") to choose among several cases. Python tests the conditions from the top
and runs only the **first** block whose condition is true:

```python
marks = 74
if marks >= 90:
    grade = "A"
elif marks >= 75:
    grade = "B"
elif marks >= 60:
    grade = "C"
elif marks >= 40:
    grade = "D"
else:
    grade = "F"
print(f"Marks {marks}: grade {grade}")
```

Output:

```text
Marks 74: grade C
```

The order matters. If the first test were `marks >= 40`, every passing mark would get a `D`.
Put the most specific or highest threshold first.

## Combining conditions

```python
age = 25
has_ticket = True
if age >= 18 and has_ticket:
    print("Entry allowed")

day = "Sat"
if day == "Sat" or day == "Sun":
    print("Weekend")

username = ""
if not username:
    print("Please enter a username")
```

Output:

```text
Entry allowed
Weekend
Please enter a username
```

A shorter way to test several values is membership: `if day in ("Sat", "Sun"):`.

## Truthiness in conditions

You can use a value directly. Empty strings, zero, empty lists and `None` are false:

```python
items = ["pen", "book"]
if items:
    print(f"You have {len(items)} items")
else:
    print("Your basket is empty")
```

Output:

```text
You have 2 items
```

## Common mistakes

| Mistake | Fix |
|---------|-----|
| `if x = 5:` | Use `==` to compare. |
| Missing colon after `if` | Every `if`, `elif` and `else` line ends with `:`. |
| `if x == 1 or 2:` | Write `if x == 1 or x == 2:` or `if x in (1, 2):`. |
| Several separate `if` where you meant `elif` | Separate `if` statements are all tested; `elif` stops at the first match. |

## Summary

- `if` runs a block when its condition is true; `else` runs otherwise.
- `elif` adds more cases; only the first true branch runs.
- Combine conditions with `and`, `or` and `not`; use `in` for several values.
- Indentation and the trailing colon are required.
