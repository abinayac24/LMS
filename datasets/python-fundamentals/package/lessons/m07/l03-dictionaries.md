## Learning objectives

- create dictionaries and read, add and remove entries,
- loop over keys, values and items,
- use `get`, `setdefault` and dictionary comprehensions,
- model simple real-world data with nested structures.

## Key-value pairs

A **dictionary** maps **keys** to **values**. Keys are unique and must be immutable (strings,
numbers and tuples are common). Dictionaries keep the order in which items were added.

```python
student = {"name": "Asha", "age": 21, "city": "Chennai"}
print(student["name"])
print(len(student))
print("age" in student)
```

Output:

```text
Asha
3
True
```

Looking up a key that does not exist raises a `KeyError`.

## Adding, changing and removing

```python
car = {"brand": "Tata", "year": 2020}
car["colour"] = "blue"
car["year"] = 2022
print(car)
removed = car.pop("colour")
print(removed, car)
del car["year"]
print(car)
```

Output:

```text
{'brand': 'Tata', 'year': 2022, 'colour': 'blue'}
blue {'brand': 'Tata', 'year': 2022}
{'brand': 'Tata'}
```

## get: a safe lookup

```python
stock = {"pen": 40, "book": 12}
print(stock.get("pen"))
print(stock.get("bag"))
print(stock.get("bag", 0))
```

Output:

```text
40
None
0
```

`get(key, default)` returns the default instead of raising an error.

## Looping

```python
prices = {"tea": 15, "coffee": 25, "milk": 30}
for key in prices:
    print(key)
for value in prices.values():
    print(value)
for key, value in prices.items():
    print(f"{key} -> {value}")
print(list(prices.keys()))
```

Output:

```text
tea
coffee
milk
15
25
30
tea -> 15
coffee -> 25
milk -> 30
['tea', 'coffee', 'milk']
```

## Counting with a dictionary

A very common task is counting how often something occurs:

```python
text = "banana"
counts = {}
for letter in text:
    counts[letter] = counts.get(letter, 0) + 1
print(counts)
```

Output:

```text
{'b': 1, 'a': 3, 'n': 2}
```

## Merging and updating

```python
defaults = {"theme": "light", "font": 12}
settings = {"font": 14}
merged = defaults | settings
print(merged)
defaults.update(settings)
print(defaults)
```

Output:

```text
{'theme': 'light', 'font': 14}
{'theme': 'light', 'font': 14}
```

The `|` operator needs Python 3.9 or newer; later values win.

## Nested data

Real data often nests lists and dictionaries:

```python
course = {
    "title": "Python Fundamentals",
    "modules": ["Intro", "Variables", "Loops"],
    "instructor": {"name": "Dr. Rao", "city": "Chennai"},
}
print(course["modules"][1])
print(course["instructor"]["name"])
course["modules"].append("Functions")
print(len(course["modules"]))
```

Output:

```text
Variables
Dr. Rao
4
```

## Dictionary comprehensions

```python
squares = {n: n * n for n in range(1, 6)}
print(squares)
marks = {"Asha": 88, "Ravi": 45, "Meena": 95}
passed = {name: m for name, m in marks.items() if m >= 50}
print(passed)
```

Output:

```text
{1: 1, 2: 4, 3: 9, 4: 16, 5: 25}
{'Asha': 88, 'Meena': 95}
```

## Summary

- A dictionary maps unique, immutable keys to values; use `[]` or `get` to read.
- Loop with `.keys()`, `.values()` and `.items()`.
- `counts[x] = counts.get(x, 0) + 1` is the classic counting pattern.
- Dictionaries can nest lists and other dictionaries; comprehensions build new ones.
