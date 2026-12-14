## Learning objectives

- write statements and understand how Python ends them,
- use indentation correctly,
- add comments and use `print` with its `sep` and `end` options.

## Statements

A Python program is a list of **statements**, run from top to bottom. Usually one statement sits
on one line and the line break ends it:

```python
greeting = "Good morning"
print(greeting)
```

You may put two statements on one line with a semicolon, but the convention is one per line.

## Indentation is part of the syntax

Many languages use braces to group code. Python uses **indentation**: lines that belong together
are indented by the same amount, normally four spaces. A line ending in a colon (`:`) opens a
block, and the next lines must be indented.

```python
temperature = 31
if temperature > 30:
    print("It is hot")
    print("Drink water")
print("Done")
```

Output:

```text
It is hot
Drink water
Done
```

The first two `print` calls belong to the `if` block. The last one is indented less, so it runs
no matter what. Mixing tabs and spaces, or indenting inconsistently, causes an
`IndentationError`. Configure your editor to insert four spaces when you press Tab.

## Comments

A comment is a note for humans. Python ignores everything from `#` to the end of the line.

```python
# Convert minutes to seconds
minutes = 5
seconds = minutes * 60  # 60 seconds in a minute
print(seconds)
```

Good comments explain *why* something is done, not what the code already says. Python has no
special multi-line comment, so use several lines that each start with `#`.

## Names are case sensitive

`score`, `Score` and `SCORE` are three different names. Keywords such as `if` and `for`, and
built-in functions such as `print`, also have exact spellings, so `Print("hi")` fails.

## More about print

`print` can take several values and writes them separated by a space, followed by a newline.
Two keyword options change that:

```python
print("2026", "12", "01", sep="-")
print("Loading", end="...")
print("done")
print("Tab\tseparated")
print("Line one\nLine two")
```

Output:

```text
2026-12-01
Loading...done
Tab	separated
Line one
Line two
```

- `sep` sets what goes between values.
- `end` sets what is written at the end (a newline by default).
- `\n` is a newline and `\t` is a tab inside a string.

## Long lines

Statements can continue inside brackets without any special character:

```python
total = (10 + 20 +
         30 + 40)
print(total)
```

Output:

```text
100
```

## Summary

- One statement per line; a colon opens an indented block.
- Indent with four spaces and be consistent.
- `#` starts a comment.
- `print(..., sep=..., end=...)` controls how output is joined and ended.
- Names are case sensitive.
