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
