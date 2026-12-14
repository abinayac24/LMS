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
