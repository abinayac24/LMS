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
