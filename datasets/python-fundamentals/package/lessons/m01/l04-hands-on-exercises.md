Try each exercise on your own first, then compare with the solution. There is usually more than
one correct answer.

## Exercises

**1. Greeting.** Store your first name in a variable called `name` and print
`Hello, <name>! Welcome to Python.` using `print` with two arguments.

**2. Receipt.** Print these three lines using one `print` call per line: the word `Receipt`, a
line of ten dashes, and `Total: 250`.

**3. Dates.** Print the numbers 31, 12 and 2026 on one line separated by slashes, so that the
output is `31/12/2026`. Use the `sep` option.

**4. Same line.** Use two `print` calls to display `Python is fun` on a single line of output.
The first call must print `Python is` and the second `fun`.

**5. Fix the block.** This program should print `Positive` and then `Finished`, but it fails
with an error. Explain why and write the corrected version.

```text
number = 8
if number > 0:
print("Positive")
print("Finished")
```

**6. Comment it.** Add a comment above each line of the following program that explains why
the line is there, not just what it does:

```text
radius = 5
area = 3.14159 * radius * radius
print(area)
```

## Solutions

**1.**

```python
name = "Asha"
print("Hello,", name + "! Welcome to Python.")
```

`print("Hello,", name, ...)` would insert a space before the exclamation mark, so we join the
punctuation to the name with `+` (joining strings is covered in Module 2).

**2.**

```python
print("Receipt")
print("----------")
print("Total: 250")
```

**3.**

```python
print(31, 12, 2026, sep="/")
```

**4.**

```python
print("Python is", end=" ")
print("fun")
```

**5.** The line after `if number > 0:` is not indented, so Python raises an
`IndentationError: expected an indented block`. Indent the `print("Positive")` line by four
spaces:

```python
number = 8
if number > 0:
    print("Positive")
print("Finished")
```

**6.** One possible answer:

```python
# The circle's radius in centimetres
radius = 5
# Area formula: pi times radius squared, using 3.14159 as an approximation of pi
area = 3.14159 * radius * radius
# Show the result so the user can read it
print(area)
```

Output of the corrected program: `78.53975`.
