MODULE = {
    "n": 4,
    "title": "Conditional Statements",
    "description": "Make programs decide: if, elif and else, nested conditions, conditional "
    "expressions and the match statement.",
    "concepts_description": "Choosing between actions with if, elif and else, then nested "
    "decisions, one-line conditional expressions and match.",
    "concepts": [
        {
            "slug": "if-elif-else",
            "title": "if, elif and else",
            "minutes": 25,
            "body": r'''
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
''',
        },
        {
            "slug": "nested-conditions-and-match",
            "title": "Nested conditions, conditional expressions and match",
            "minutes": 25,
            "body": r'''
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
''',
        },
    ],
    "exercises": {
        "minutes": 40,
        "body": r'''
## Exercises

**1. Positive, negative or zero.** For `n = -8`, print `positive`, `negative` or `zero`.

**2. Ticket price.** Children under 5 are free, ages 5 to 17 pay 100, ages 18 to 59 pay 250 and
ages 60 and over pay 150. For `age = 65` print the price.

**3. Grade.** Using the grading thresholds in the lesson (90 A, 75 B, 60 C, 40 D, else F),
print the grade for `marks = 40`.

**4. Login check.** Given `username = "admin"` and `password = "secret"`, print `Welcome` only
if both are correct (`"admin"` and `"secret"`), otherwise `Access denied`.

**5. Largest of three.** For `a = 14`, `b = 27`, `c = 9`, print the largest using `if`
statements only (do not use `max`).

**6. Weekend.** For `day = "Sun"`, print `weekend` if the day is Sat or Sun, otherwise
`weekday`. Use `in`.

**7. Days in month.** With `month = 2` and `leap = False` print the number of days
(31 for months 1, 3, 5, 7, 8, 10, 12; 30 for 4, 6, 9, 11; February 28 or 29). Use `match`
(Python 3.10+).

## Solutions

**1.**

```python
n = -8
if n > 0:
    print("positive")
elif n < 0:
    print("negative")
else:
    print("zero")
```

Output: `negative`.

**2.**

```python
age = 65
if age < 5:
    price = 0
elif age < 18:
    price = 100
elif age < 60:
    price = 250
else:
    price = 150
print(price)
```

Output: `150`.

**3.**

```python
marks = 40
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
print(grade)
```

Output: `D`.

**4.**

```python
username = "admin"
password = "secret"
if username == "admin" and password == "secret":
    print("Welcome")
else:
    print("Access denied")
```

Output: `Welcome`. (Real programs never store plain-text passwords; this exercise practises the
condition only.)

**5.**

```python
a, b, c = 14, 27, 9
if a >= b and a >= c:
    largest = a
elif b >= a and b >= c:
    largest = b
else:
    largest = c
print(largest)
```

Output: `27`.

**6.**

```python
day = "Sun"
if day in ("Sat", "Sun"):
    print("weekend")
else:
    print("weekday")
```

Output: `weekend`.

**7.**

```python
month = 2
leap = False
match month:
    case 1 | 3 | 5 | 7 | 8 | 10 | 12:
        days = 31
    case 4 | 6 | 9 | 11:
        days = 30
    case 2:
        days = 29 if leap else 28
    case _:
        days = None
print(days)
```

Output: `28`.
''',
    },
    "quiz": {
        "minutes": 15,
        "body": r'''
## Multiple choice

**Q1.** Which keyword adds an extra condition after an `if`?

- A. `elseif`
- B. `elif`
- C. `else if`
- D. `otherwise`

**Q2.** What is printed?

```text
x = 5
if x > 3:
    print("A")
elif x > 1:
    print("B")
else:
    print("C")
```

- A. `A`
- B. `B`
- C. `A` and `B`
- D. `C`

**Q3.** Which symbol ends the first line of an `if` statement?

- A. `;`
- B. `{`
- C. `:`
- D. `then`

**Q4.** What does `"yes" if 4 > 9 else "no"` evaluate to?

- A. `"yes"`
- B. `"no"`
- C. `True`
- D. an error

**Q5.** In a `match` statement, which pattern matches anything?

- A. `case *:`
- B. `case any:`
- C. `case _:`
- D. `case else:`

**Q6.** Which condition is true for a value of `0`?

- A. `if 0:`
- B. `if not 0:`
- C. `if 0 == 1:`
- D. `if 0 is None:`

## True or false

**Q7.** If several `elif` conditions are true, all of their blocks run. (True / False)

**Q8.** `if x == 1 or 2:` correctly tests whether `x` is 1 or 2. (True / False)

## Short answer

**Q9.** Write an `if/else` that prints `pass` when `score` is 40 or more and `fail` otherwise.

**Q10.** Why does the order of `elif` tests matter in a grading program?

## Answer key

1. **B.** `elif`.
2. **A.** `5 > 3` is true, so only the first block runs.
3. **C.** A colon.
4. **B.** The condition is false, so the value after `else` is used.
5. **C.** `_` is the wildcard pattern.
6. **B.** `not 0` is `True`.
7. **False.** Only the first true branch runs.
8. **False.** `2` is always true, so the condition is always true. Write `x == 1 or x == 2`,
   or `x in (1, 2)`.
9. ```python
   if score >= 40:
       print("pass")
   else:
       print("fail")
   ```
10. The conditions are tested from the top and the first true one wins, so a loose test placed
    first (for example `marks >= 40`) would hide the stricter tests below it.
''',
    },
    "cheatsheet": {
        "title": "Conditional Statements - quick reference",
        "blocks": [
            ("h", "if / elif / else"),
            ("c", 'if marks >= 90:\n    grade = "A"\nelif marks >= 60:\n    grade = "C"\nelse:\n    grade = "F"'),
            ("b", "Only the first true branch runs. Each header ends with a colon; the body is indented."),
            ("h", "Combining conditions"),
            ("c", 'if age >= 18 and has_id: ...\nif day in ("Sat", "Sun"): ...\nif not username: ...      # empty string is false\nif x == 1 or x == 2: ...  # NOT: x == 1 or 2'),
            ("h", "Conditional expression"),
            ("c", 'label = "adult" if age >= 18 else "minor"'),
            ("h", "match (Python 3.10+)"),
            ("c", 'match command:\n    case "start": ...\n    case "pause" | "wait": ...\n    case (x, 0): ...      # sequence pattern\n    case _: ...           # anything else'),
            ("h", "Common mistakes"),
            ("b", "Using = instead of == in a condition."),
            ("b", "Forgetting the colon or the indentation."),
            ("b", "Putting a loose test first in an elif chain."),
            ("b", "Using separate ifs when only one outcome should run."),
        ],
    },
    "reading": {
        "title": "Python Tutorial: if statements (python.org)",
        "url": "https://docs.python.org/3/tutorial/controlflow.html#if-statements",
        "note": "The control-flow chapter of the official tutorial covers if, elif and else and "
        "continues into loops and match, which you meet in this module and the next.",
    },
}
