MODULE = {
    "n": 2,
    "title": "Variables and Data Types",
    "description": "Store and name values with variables, work with the core data types "
    "(integers, floats, booleans and strings) and convert between types safely.",
    "concepts_description": "Variables and assignment, numbers and strings, and converting "
    "between types.",
    "concepts": [
        {
            "slug": "variables-and-assignment",
            "title": "Variables and assignment",
            "minutes": 20,
            "body": r'''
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
''',
        },
        {
            "slug": "numbers-and-strings",
            "title": "Numbers, booleans and strings",
            "minutes": 30,
            "body": r'''
## Learning objectives

- tell `int`, `float`, `bool` and `str` apart,
- use string indexing, slicing and common methods,
- build text with f-strings.

## Numbers

Python has whole numbers (`int`) and decimal numbers (`float`):

```python
students = 42
average = 71.5
print(students + 8, average * 2)
print(type(students), type(average))
```

Output:

```text
50 143.0
<class 'int'> <class 'float'>
```

Integers can be as large as memory allows. Floats are approximations stored in binary, so some
decimals cannot be represented exactly. You will see `0.1 + 0.2` produce `0.30000000000000004`.
For money or exact decimals, use the `decimal` module in more advanced work.

## Booleans

A `bool` has exactly two values, `True` and `False` (capital first letter). Comparisons produce
booleans:

```python
print(5 > 3)
print(5 == 3)
print(type(True))
```

Output:

```text
True
False
<class 'bool'>
```

## Strings

A string (`str`) is a sequence of characters. Use single or double quotes. Triple quotes allow
several lines.

```python
single = 'Python'
double = "It's easy"
multi = """Line one
Line two"""
print(single, double)
print(multi)
```

Output:

```text
Python It's easy
Line one
Line two
```

### Indexing and slicing

Characters are numbered from 0. Negative numbers count from the end. A slice `s[start:stop]`
includes `start` and stops before `stop`.

```python
word = "Programming"
print(word[0])
print(word[-1])
print(word[0:7])
print(word[3:])
print(word[::-1])
print(len(word))
```

Output:

```text
P
g
Program
gramming
gnimmargorP
11
```

Strings are **immutable**: you cannot change a character in place. `word[0] = "p"` raises a
`TypeError`. Build a new string instead.

### Joining and repeating

```python
first = "Data"
second = "Science"
print(first + " " + second)
print("-" * 12)
```

Output:

```text
Data Science
------------
```

### Useful methods

```python
text = "  Learn Python Fast  "
print(text.strip())
print(text.strip().lower())
print(text.strip().upper())
print(text.replace("Fast", "Well").strip())
print("a,b,c".split(","))
print("-".join(["2026", "12", "01"]))
print("python".startswith("py"), "python".find("th"))
```

Output:

```text
Learn Python Fast
learn python fast
LEARN PYTHON FAST
Learn Python Well
['a', 'b', 'c']
2026-12-01
True 2
```

A method never changes the original string; it returns a new one.

## f-strings

An f-string starts with `f` and puts expressions in braces. It is the clearest way to build
messages:

```python
name = "Ravi"
marks = 87.456
print(f"{name} scored {marks:.1f} out of 100")
print(f"{name!r} has {len(name)} letters")
print(f"{1234567:,}")
```

Output:

```text
Ravi scored 87.5 out of 100
'Ravi' has 4 letters
1,234,567
```

`:.1f` means one digit after the decimal point, and `:,` adds thousands separators.

## Summary

- `int`, `float`, `bool` and `str` are the four basic types.
- Strings are indexed from 0, sliced with `[start:stop]` and are immutable.
- Methods such as `strip`, `lower`, `replace`, `split` and `join` return new values.
- Use f-strings for readable formatted output.
''',
        },
        {
            "slug": "type-conversion-and-input",
            "title": "Type conversion, truthiness and user input",
            "minutes": 25,
            "body": r'''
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
''',
        },
    ],
    "exercises": {
        "minutes": 40,
        "body": r'''
## Exercises

**1. Swap.** Set `a = 5` and `b = 9`, swap them without a third variable and print both.

**2. Initials.** Given `first = "Grace"` and `last = "Hopper"`, print the initials in capitals
(`GH`).

**3. Reverse and shout.** Given `word = "level"`, print it reversed in upper case. Then print
whether the reversed word equals the original (`True`/`False`).

**4. Receipt line.** With `item = "Notebook"`, `qty = 3` and `price = 45.5`, use an f-string to
print `Notebook x 3 = 136.50`.

**5. Clean up.** The text `"  python,java,go  "` has spaces around it. Remove them, split the
result into a list of languages and print the list in the form `python | java | go`.

**6. Convert and add.** The variables `a = "12"` and `b = "30"` hold text. Print their numeric
sum.

**7. Truthiness.** Without running it, predict the output of
`print(bool(""), bool(" "), bool(0.0), bool("0"))`, then check your prediction.

**8. Age next year.** The value `entered = "19"` is what `input()` would have returned. Compute
and print the age next year as an integer.

## Solutions

**1.**

```python
a = 5
b = 9
a, b = b, a
print(a, b)
```

Output: `9 5`.

**2.**

```python
first = "Grace"
last = "Hopper"
print(first[0].upper() + last[0].upper())
```

Output: `GH`.

**3.**

```python
word = "level"
reversed_word = word[::-1]
print(reversed_word.upper())
print(reversed_word == word)
```

Output: `LEVEL` then `True` ("level" is a palindrome).

**4.**

```python
item = "Notebook"
qty = 3
price = 45.5
print(f"{item} x {qty} = {qty * price:.2f}")
```

Output: `Notebook x 3 = 136.50`.

**5.**

```python
text = "  python,java,go  "
languages = text.strip().split(",")
print(" | ".join(languages))
```

Output: `python | java | go`.

**6.**

```python
a = "12"
b = "30"
print(int(a) + int(b))
```

Output: `42`. Without `int()` the `+` would join the strings into `1230`.

**7.** `False True False True`: an empty string is false; a string with a space is not empty;
`0.0` is false; the text `"0"` is not empty, so it is true.

```python
print(bool(""), bool(" "), bool(0.0), bool("0"))
```

**8.**

```python
entered = "19"
age_next_year = int(entered) + 1
print(age_next_year)
```

Output: `20`.
''',
    },
    "quiz": {
        "minutes": 15,
        "body": r'''
## Multiple choice

**Q1.** Which is a valid variable name?

- A. `2nd_place`
- B. `total-marks`
- C. `total_marks`
- D. `class`

**Q2.** What is the value of `"Python"[1:4]`?

- A. `"Pyt"`
- B. `"yth"`
- C. `"ytho"`
- D. `"Pyth"`

**Q3.** What does `type(3.0)` return?

- A. `<class 'int'>`
- B. `<class 'float'>`
- C. `<class 'str'>`
- D. `<class 'decimal'>`

**Q4.** What does `input()` always return?

- A. an integer
- B. a float
- C. a string
- D. whatever the user typed, in its natural type

**Q5.** What is the output of `print(int(9.99))`?

- A. `10`
- B. `9.99`
- C. `9`
- D. an error

**Q6.** Which expression produces `"ab12"`?

- A. `"ab" + 12`
- B. `"ab" + str(12)`
- C. `"ab", 12`
- D. `"ab" - "12"`

## True or false

**Q7.** Strings in Python can be changed in place with `word[0] = "X"`. (True / False)

**Q8.** `bool("False")` is `False`. (True / False)

## Short answer

**Q9.** Write an f-string expression that prints the variable `pi_value = 3.14159` with two
decimal places.

**Q10.** After `x = 4` and `x += 3`, what is `x`? Explain in one sentence.

## Answer key

1. **C.** Names cannot start with a digit, contain hyphens, or be keywords.
2. **B.** Index 1 up to but not including 4: `"yth"`.
3. **B.** `3.0` is a float.
4. **C.** `input()` returns a string, so convert it when you need a number.
5. **C.** `int()` truncates toward zero.
6. **B.** Convert the number to text before joining.
7. **False.** Strings are immutable; build a new string instead.
8. **False.** A non-empty string is true, including `"False"`.
9. `print(f"{pi_value:.2f}")` prints `3.14`.
10. `x` is 7, because `x += 3` means `x = x + 3`.
''',
    },
    "cheatsheet": {
        "title": "Variables and Data Types - quick reference",
        "blocks": [
            ("h", "Core types"),
            ("c", 'int     42, -7          float   3.14, 2.0\nbool    True, False     str     "text", \'text\'\nNoneType  None   (the value that means "nothing")'),
            ("h", "Naming"),
            ("b", "snake_case for variables, CAPITALS for constants, no leading digit, no keywords."),
            ("h", "Strings"),
            ("c", 's = "Programming"\ns[0]  s[-1]  s[0:7]  s[3:]  s[::-1]  len(s)\ns.strip()  s.lower()  s.upper()  s.replace("a", "b")\n"a,b".split(",")   "-".join(["a", "b"])\nf"{value:.2f}"   f"{big:,}"'),
            ("b", "Strings are immutable: methods return new strings."),
            ("h", "Conversion"),
            ("c", 'int("42")   float("3.5")   str(100)   bool(0)\nint(7.9) -> 7 (truncates)   round(7.9) -> 8'),
            ("h", "Falsy values"),
            ("p", "False, None, 0, 0.0, empty string, empty list/tuple/dict/set. Everything else is true."),
            ("h", "Input"),
            ("c", 'age = int(input("Age: "))   # input() returns text; convert it'),
            ("h", "Common mistakes"),
            ("b", 'Adding a string and a number: "5" + 3 is a TypeError.'),
            ("b", "int('abc') raises ValueError."),
            ("b", "Using a variable before assigning it raises NameError."),
        ],
    },
    "reading": {
        "title": "Python Library Reference: Built-in Types (python.org)",
        "url": "https://docs.python.org/3/library/stdtypes.html",
        "note": "The Built-in Types page is the reference for numbers, strings and the other "
        "basic types, including the full list of string methods.",
    },
}
