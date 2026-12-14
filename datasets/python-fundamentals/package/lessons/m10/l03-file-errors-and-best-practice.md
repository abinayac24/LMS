## Learning objectives

- anticipate and handle the common file exceptions,
- check for files before using them and clean up after yourself,
- apply safe habits when reading and writing files.

## Things that go wrong

Files live outside your program, so many things can fail: the file might not exist, you might
not have permission, the disk might be full or the text might not be valid in the encoding you
chose. Python reports these as exceptions, all of them subclasses of `OSError` or
`UnicodeError`:

| Exception | Meaning |
|-----------|---------|
| `FileNotFoundError` | the file or folder does not exist |
| `PermissionError` | you are not allowed to use it |
| `IsADirectoryError` | you tried to open a folder as a file |
| `FileExistsError` | the file exists (for mode `"x"`) |
| `UnicodeDecodeError` | the bytes are not valid in the chosen encoding |

## Handling a missing file

```python
def read_lines(filename):
    try:
        with open(filename, encoding="utf-8") as file:
            return file.read().splitlines()
    except FileNotFoundError:
        print(f"{filename} was not found")
        return []


print(read_lines("does_not_exist.txt"))
```

Output:

```text
does_not_exist.txt was not found
[]
```

The `with` statement still closes the file correctly if a different error occurs in the middle of
reading.

## Check first, or just try?

You can test before opening:

```python
from pathlib import Path

path = Path("settings.txt")
if path.exists():
    print("found")
else:
    print("not found")
```

Output:

```text
not found
```

But the file could disappear between the check and the open. The safer Python habit is to
**just try and handle the exception**, as in the previous example. Use `exists()` when you need
to make a decision, such as whether to create a default file.

## Creating a file only if it is new

Mode `"x"` refuses to overwrite:

```python
try:
    with open("config.txt", "x", encoding="utf-8") as file:
        file.write("theme=light\n")
    print("created")
except FileExistsError:
    print("config already exists, left unchanged")

try:
    with open("config.txt", "x", encoding="utf-8") as file:
        file.write("theme=dark\n")
except FileExistsError:
    print("config already exists, left unchanged")
```

Output:

```text
created
config already exists, left unchanged
```

## Reading data defensively

When a file holds values you expect to be numbers, expect some lines to be wrong:

```python
with open("numbers.txt", "w", encoding="utf-8") as file:
    file.write("10\n20\nabc\n\n30\n")

total = 0
skipped = 0
with open("numbers.txt", encoding="utf-8") as file:
    for line in file:
        text = line.strip()
        if not text:
            continue
        try:
            total += int(text)
        except ValueError:
            skipped += 1
print("Total:", total, "Skipped:", skipped)
```

Output:

```text
Total: 60 Skipped: 1
```

## Cleaning up

Programs that create temporary files should remove them:

```python
from pathlib import Path

for name in ["numbers.txt", "config.txt", "notes.txt"]:
    path = Path(name)
    path.unlink(missing_ok=True)
print(Path("numbers.txt").exists())
```

Output:

```text
False
```

`unlink(missing_ok=True)` deletes a file and does not complain if it is already gone.
`shutil.rmtree` removes a whole folder; use it with great care.

## Good practice checklist

1. Always use `with open(...)`.
2. Always give `encoding="utf-8"` for text.
3. Use `"w"` only when you intend to replace the file; use `"a"` to add.
4. Build paths with `pathlib`, not by joining strings with slashes.
5. Handle `FileNotFoundError` and `PermissionError` where the user could cause them.
6. Never build file names from untrusted input without checking them; a name such as
   `../../secret` could point outside your folder.
7. Read large files line by line instead of loading everything.

## Summary

- File problems raise `OSError` subclasses such as `FileNotFoundError` and `PermissionError`.
- Try the operation and handle the exception rather than only checking first.
- Mode `"x"` prevents accidental overwrites; `unlink(missing_ok=True)` removes files safely.
- Follow the checklist: `with`, encoding, the right mode and `pathlib`.
