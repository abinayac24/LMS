## Learning objectives

- open files in read, write and append modes,
- use the `with` statement so files are always closed,
- read a whole file, line by line, or into a list, and write lines back.

## Why files?

Variables disappear when a program ends. Files store data permanently so a program can save its
results and load them again later.

## Opening a file

`open(filename, mode)` returns a file object. The most useful modes are:

| Mode | Meaning |
|------|---------|
| `"r"` | read (default); the file must exist |
| `"w"` | write; creates the file or **erases** an existing one |
| `"a"` | append; adds to the end, creating the file if needed |
| `"x"` | create; fails if the file already exists |

Always pass `encoding="utf-8"` for text files so the result does not depend on the operating
system.

## The with statement

A file must be closed when you finish, otherwise data may not be saved and resources leak. The
`with` statement closes it automatically, even if an error occurs:

```python
with open("notes.txt", "w", encoding="utf-8") as file:
    file.write("First line\n")
    file.write("Second line\n")
    file.write("Third line\n")

print("File written")
```

Output:

```text
File written
```

`write` does not add a newline for you; include `\n`. After the `with` block the file is closed.

## Reading a file

```python
with open("notes.txt", "r", encoding="utf-8") as file:
    content = file.read()
print(content)
print(len(content))
```

Output:

```text
First line
Second line
Third line

34
```

(The blank line appears because `content` already ends with a newline and `print` adds another.)

Other ways to read:

```python
with open("notes.txt", encoding="utf-8") as file:
    first = file.readline()
    rest = file.readlines()
print(repr(first))
print(rest)

with open("notes.txt", encoding="utf-8") as file:
    for number, line in enumerate(file, start=1):
        print(number, line.strip())
```

Output:

```text
'First line\n'
['Second line\n', 'Third line\n']
1 First line
2 Second line
3 Third line
```

Looping directly over the file object reads one line at a time, so it works even for very large
files because the whole file is never held in memory. `strip()` removes the trailing newline.

## Appending

```python
with open("notes.txt", "a", encoding="utf-8") as file:
    file.write("Fourth line\n")

with open("notes.txt", encoding="utf-8") as file:
    lines = file.read().splitlines()
print(len(lines), lines[-1])
```

Output:

```text
4 Fourth line
```

Opening with `"w"` instead would have erased the three earlier lines. Be careful with `"w"`.

## Writing several lines

```python
shopping = ["milk", "bread", "eggs"]
with open("shopping.txt", "w", encoding="utf-8") as file:
    for item in shopping:
        file.write(item + "\n")
    file.writelines(["tea\n", "sugar\n"])

with open("shopping.txt", encoding="utf-8") as file:
    print(file.read().split())
```

Output:

```text
['milk', 'bread', 'eggs', 'tea', 'sugar']
```

## A small processing example

```python
with open("scores.txt", "w", encoding="utf-8") as file:
    file.write("Asha,88\nRavi,72\nMeena,95\n")

total = 0
count = 0
with open("scores.txt", encoding="utf-8") as file:
    for line in file:
        name, score = line.strip().split(",")
        total += int(score)
        count += 1
print(f"Average of {count} students: {total / count:.1f}")
```

Output:

```text
Average of 3 students: 85.0
```

## Summary

- Use `with open(name, mode, encoding="utf-8") as file:` so the file is closed for you.
- `"r"` reads, `"w"` overwrites, `"a"` appends.
- `read()`, `readline()`, `readlines()` or looping over the file read text; `write()` and
  `writelines()` do not add newlines.
- Loop over the file to process large files line by line.
