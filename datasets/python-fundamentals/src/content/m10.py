MODULE = {
    "n": 10,
    "title": "File Handling",
    "description": "Read and write text files safely with open and the with statement, work "
    "with paths using pathlib, process CSV and JSON data and handle common file errors.",
    "concepts_description": "Reading and writing text files, paths with CSV and JSON, and "
    "handling file errors safely.",
    "concepts": [
        {
            "slug": "reading-and-writing-text",
            "title": "Reading and writing text files",
            "minutes": 30,
            "body": r'''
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
''',
        },
        {
            "slug": "paths-csv-json",
            "title": "Paths, CSV and JSON",
            "minutes": 35,
            "body": r'''
## Learning objectives

- build and inspect file paths with `pathlib`,
- read and write CSV files with the `csv` module,
- save and load structured data with the `json` module.

## Paths with pathlib

A **path** says where a file is. The `pathlib` module treats paths as objects and works on
every operating system:

```python
from pathlib import Path

folder = Path("data")
folder.mkdir(exist_ok=True)

report = folder / "report.txt"
report.write_text("Quarterly report\n", encoding="utf-8")

print(report)
print(report.name, report.suffix, report.stem)
print(report.exists(), report.is_file(), folder.is_dir())
print(report.read_text(encoding="utf-8").strip())
print(sorted(p.name for p in folder.iterdir()))
```

Output:

```text
data/report.txt
report.txt .txt report
True True True
Quarterly report
['report.txt']
```

(On Windows the path prints with a backslash: `data\report.txt`.) The `/` operator joins path
parts, so you never have to worry about separators. `write_text` and `read_text` are shortcuts
for small files.

Useful `Path` features:

```python
from pathlib import Path

p = Path("data") / "report.txt"
print(p.parent.name)
print(p.with_suffix(".csv").name)
print([f.name for f in Path("data").glob("*.txt")])
```

Output:

```text
data
report.csv
['report.txt']
```

## CSV files

CSV (comma-separated values) stores a table as text. Do not split on commas yourself: quoted
fields can contain commas. Use the `csv` module.

```python
import csv

rows = [
    ["name", "course", "mark"],
    ["Asha", "Python", 88],
    ["Ravi", "Python", 72],
    ["Meena", "Data, Basics", 95],
]
with open("marks.csv", "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerows(rows)

with open("marks.csv", newline="", encoding="utf-8") as file:
    for row in csv.reader(file):
        print(row)
```

Output:

```text
['name', 'course', 'mark']
['Asha', 'Python', '88']
['Ravi', 'Python', '72']
['Meena', 'Data, Basics', '95']
```

Pass `newline=""` when opening CSV files. Every value read back is a **string**, so convert with
`int()` where needed. Notice that `"Data, Basics"` stayed in one field.

`DictReader` and `DictWriter` use the header row as keys:

```python
import csv

with open("marks.csv", newline="", encoding="utf-8") as file:
    students = list(csv.DictReader(file))

best = max(students, key=lambda s: int(s["mark"]))
print(best["name"], best["mark"])

with open("passed.csv", "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=["name", "mark"])
    writer.writeheader()
    for student in students:
        if int(student["mark"]) >= 80:
            writer.writerow({"name": student["name"], "mark": student["mark"]})

with open("passed.csv", encoding="utf-8") as file:
    print(file.read().strip().splitlines())
```

Output:

```text
Meena 95
['name,mark', 'Asha,88', 'Meena,95']
```

## JSON files

JSON is a text format for structured data (dictionaries, lists, strings, numbers, booleans and
`null`) used by most web services. Python's `json` module converts between JSON and Python
objects:

```python
import json

course = {
    "title": "Python Fundamentals",
    "modules": 10,
    "published": False,
    "tags": ["python", "beginner"],
    "instructor": None,
}

with open("course.json", "w", encoding="utf-8") as file:
    json.dump(course, file, indent=2)

with open("course.json", encoding="utf-8") as file:
    loaded = json.load(file)

print(loaded["tags"][0], loaded["modules"] + 1)
print(loaded == course)

text = json.dumps({"ok": True, "items": [1, 2]})
print(text)
print(json.loads(text)["items"])
```

Output:

```text
python 11
True
{"ok": true, "items": [1, 2]}
[1, 2]
```

- `json.dump` / `json.load` work with files; `json.dumps` / `json.loads` work with strings.
- Python `True`, `False` and `None` become JSON `true`, `false` and `null`.
- JSON keys are always strings, and only basic types can be stored. Objects such as sets or your
  own classes need converting first.

## Summary

- `pathlib.Path` builds paths with `/` and offers `exists`, `read_text`, `write_text`, `glob`.
- Use `csv.reader`/`writer` or `DictReader`/`DictWriter`; open CSV with `newline=""`.
- `json.dump`/`load` for files and `dumps`/`loads` for strings keep structure intact.
''',
        },
        {
            "slug": "file-errors-and-best-practice",
            "title": "Handling file errors and good practice",
            "minutes": 25,
            "body": r'''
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
''',
        },
    ],
    "exercises": {
        "minutes": 45,
        "body": r'''
## Exercises

**1. Write and read.** Write the three lines `red`, `green`, `blue` to `colours.txt`, then read
the file and print the number of lines.

**2. Append.** Append the line `yellow` to `colours.txt` and print all four lines on one line,
separated by commas.

**3. Number the lines.** Print each line of `colours.txt` with a line number, like `1: red`.

**4. Longest line.** Print the longest colour name in `colours.txt`.

**5. Copy a file.** Copy `colours.txt` to `colours_copy.txt` line by line and confirm that both
files have the same content.

**6. CSV report.** Write a CSV file `team.csv` with the header `name,score` and the rows
`Asha,88`, `Ravi,72`, `Meena,95`. Read it back and print the average score.

**7. JSON round trip.** Save the dictionary `{"name": "Asha", "skills": ["python", "sql"]}` to
`profile.json`, load it back and print the second skill.

**8. Missing file.** Write `safe_read(filename)` that returns the file's text or the string
`"missing"` when the file does not exist. Call it on `colours.txt` and on `nothing_here.txt`.

## Solutions

**1.**

```python
with open("colours.txt", "w", encoding="utf-8") as file:
    file.write("red\ngreen\nblue\n")

with open("colours.txt", encoding="utf-8") as file:
    lines = file.read().splitlines()
print(len(lines))
```

Output: `3`.

**2.**

```python
with open("colours.txt", "a", encoding="utf-8") as file:
    file.write("yellow\n")

with open("colours.txt", encoding="utf-8") as file:
    print(",".join(file.read().splitlines()))
```

Output: `red,green,blue,yellow`.

**3.**

```python
with open("colours.txt", encoding="utf-8") as file:
    for number, line in enumerate(file, start=1):
        print(f"{number}: {line.strip()}")
```

**4.**

```python
with open("colours.txt", encoding="utf-8") as file:
    names = file.read().split()
print(max(names, key=len))
```

Output: `yellow`, which has six letters and is longer than the other names.

**5.**

```python
with open("colours.txt", encoding="utf-8") as source:
    with open("colours_copy.txt", "w", encoding="utf-8") as target:
        for line in source:
            target.write(line)

with open("colours.txt", encoding="utf-8") as a, open("colours_copy.txt", encoding="utf-8") as b:
    print(a.read() == b.read())
```

Output: `True`.

**6.**

```python
import csv

with open("team.csv", "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["name", "score"])
    writer.writerows([["Asha", 88], ["Ravi", 72], ["Meena", 95]])

with open("team.csv", newline="", encoding="utf-8") as file:
    scores = [int(row["score"]) for row in csv.DictReader(file)]
print(sum(scores) / len(scores))
```

Output: `85.0`.

**7.**

```python
import json

profile = {"name": "Asha", "skills": ["python", "sql"]}
with open("profile.json", "w", encoding="utf-8") as file:
    json.dump(profile, file)

with open("profile.json", encoding="utf-8") as file:
    loaded = json.load(file)
print(loaded["skills"][1])
```

Output: `sql`.

**8.**

```python
def safe_read(filename):
    try:
        with open(filename, encoding="utf-8") as file:
            return file.read()
    except FileNotFoundError:
        return "missing"


print(repr(safe_read("colours.txt")))
print(safe_read("nothing_here.txt"))
```

Output: `'red\ngreen\nblue\nyellow\n'` then `missing`.
''',
    },
    "quiz": {
        "minutes": 15,
        "body": r'''
## Multiple choice

**Q1.** Which mode opens a file for writing and erases any existing content?

- A. `"r"`
- B. `"a"`
- C. `"w"`
- D. `"x"`

**Q2.** Why do we use `with open(...)`?

- A. it makes the file read-only
- B. it closes the file automatically, even if an error occurs
- C. it is faster than `open`
- D. it creates a backup

**Q3.** What exception is raised when you open a file that does not exist for reading?

- A. `ValueError`
- B. `FileNotFoundError`
- C. `KeyError`
- D. `EOFError`

**Q4.** Which expression joins a folder and file name using `pathlib`?

- A. `Path("data") + "file.txt"`
- B. `Path("data") / "file.txt"`
- C. `Path("data").join("file.txt")`
- D. `Path("data", "+", "file.txt")`

**Q5.** What does `json.dumps({"a": 1})` return?

- A. a dictionary
- B. a file object
- C. a string of JSON text
- D. `None`

**Q6.** Which mode adds new text to the end of an existing file?

- A. `"w"`
- B. `"a"`
- C. `"r+"`
- D. `"x"`

## True or false

**Q7.** `file.write("hello")` automatically adds a newline. (True / False)

**Q8.** Values read from a CSV file are strings, even if they look like numbers. (True / False)

## Short answer

**Q9.** Write the code to print every line of `data.txt` without the trailing newline.

**Q10.** Why is it recommended to pass `encoding="utf-8"` when opening a text file?

## Answer key

1. **C.** `"w"` truncates (erases) an existing file.
2. **B.** `with` closes the file for you.
3. **B.** `FileNotFoundError`.
4. **B.** The `/` operator joins path parts.
5. **C.** `dumps` returns a string.
6. **B.** `"a"` appends.
7. **False.** You must add `\n` yourself.
8. **True.** Convert them with `int()` or `float()`.
9. ```python
   with open("data.txt", encoding="utf-8") as file:
       for line in file:
           print(line.strip())
   ```
10. Without it the default encoding depends on the operating system, so the same program could
    read or write different bytes on different computers.
''',
    },
    "cheatsheet": {
        "title": "File Handling - quick reference",
        "blocks": [
            ("h", "Modes"),
            ("c", '"r" read (default)   "w" write, erases   "a" append   "x" create only'),
            ("h", "Reading and writing"),
            ("c", 'with open("notes.txt", "w", encoding="utf-8") as f:\n    f.write("line\\n")\nwith open("notes.txt", encoding="utf-8") as f:\n    text = f.read()          # whole file\n    # f.readline()  f.readlines()\n    # for line in f: ...     # one line at a time'),
            ("h", "pathlib"),
            ("c", 'from pathlib import Path\np = Path("data") / "report.txt"\np.exists()  p.is_file()  p.name  p.suffix  p.parent\np.write_text("hi", encoding="utf-8")   p.read_text(encoding="utf-8")\nPath("data").mkdir(exist_ok=True)   p.unlink(missing_ok=True)'),
            ("h", "CSV and JSON"),
            ("c", 'import csv, json\ncsv.writer(f).writerows(rows)     csv.DictReader(f)   # open with newline=""\njson.dump(obj, f, indent=2)       json.load(f)\njson.dumps(obj)                   json.loads(text)'),
            ("h", "Errors"),
            ("c", "FileNotFoundError  PermissionError  FileExistsError  UnicodeDecodeError"),
            ("h", "Good practice"),
            ("b", "Always use with open(...) and encoding=\"utf-8\"."),
            ("b", "Use w only to replace a file, a to add to it."),
            ("b", "Try the operation and handle the exception."),
            ("b", "Never trust file names that come from user input."),
        ],
    },
    "reading": {
        "title": "Python Tutorial: Reading and Writing Files (python.org)",
        "url": "https://docs.python.org/3/tutorial/inputoutput.html#reading-and-writing-files",
        "note": "The official tutorial explains open(), the with statement, file methods and "
        "saving structured data with JSON.",
    },
}
