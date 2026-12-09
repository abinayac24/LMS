MODULE = {
    "n": 7,
    "title": "Lists, Tuples and Dictionaries",
    "description": "Store collections of data with lists, tuples, sets and dictionaries; "
    "learn indexing, slicing, common methods, comprehensions and when to choose each type.",
    "concepts_description": "Lists and comprehensions, tuples and sets, and dictionaries.",
    "concepts": [
        {
            "slug": "lists",
            "title": "Lists",
            "minutes": 30,
            "body": r'''
## Learning objectives

- create lists and read or change their items,
- slice lists and use the common list methods,
- write simple list comprehensions.

## Creating a list

A **list** is an ordered, changeable collection written in square brackets. It can hold values
of any type, including other lists.

```python
scores = [72, 85, 90, 64]
mixed = ["Asha", 21, True]
empty = []
matrix = [[1, 2], [3, 4]]
print(scores, len(scores))
print(matrix[1][0])
```

Output:

```text
[72, 85, 90, 64] 4
3
```

## Indexing and slicing

Lists use the same indexing rules as strings: positions start at 0 and negative positions count
from the end.

```python
colours = ["red", "green", "blue", "yellow", "purple"]
print(colours[0], colours[-1])
print(colours[1:3])
print(colours[:2])
print(colours[::2])
print(colours[::-1])
```

Output:

```text
red purple
['green', 'blue']
['red', 'green']
['red', 'blue', 'purple']
['purple', 'yellow', 'blue', 'green', 'red']
```

## Changing a list

Lists are **mutable**:

```python
tasks = ["email", "report", "call"]
tasks[1] = "presentation"
tasks.append("lunch")
tasks.insert(0, "plan")
print(tasks)
tasks.remove("call")
last = tasks.pop()
print(tasks, last)
del tasks[0]
print(tasks)
```

Output:

```text
['plan', 'email', 'presentation', 'call', 'lunch']
['plan', 'email', 'presentation'] lunch
['email', 'presentation']
```

| Method | What it does |
|--------|--------------|
| `append(x)` | add `x` to the end |
| `insert(i, x)` | insert `x` before position `i` |
| `extend(items)` | add every item of another sequence |
| `remove(x)` | delete the first `x` (error if missing) |
| `pop(i)` | remove and return item `i` (last by default) |
| `index(x)` | position of the first `x` |
| `count(x)` | how many times `x` appears |
| `sort()` | sort in place |
| `reverse()` | reverse in place |

## Sorting and common functions

```python
nums = [5, 2, 9, 1, 7]
print(sorted(nums))
print(sorted(nums, reverse=True))
print(nums)
nums.sort()
print(nums)
print(len(nums), min(nums), max(nums), sum(nums))
print(9 in nums)
```

Output:

```text
[1, 2, 5, 7, 9]
[9, 7, 5, 2, 1]
[5, 2, 9, 1, 7]
[1, 2, 5, 7, 9]
5 1 9 24
True
```

`sorted()` returns a new list; `list.sort()` changes the list and returns `None`.

## Copies and references

Assigning a list to another name does not copy it:

```python
a = [1, 2, 3]
b = a
b.append(4)
print(a)

c = a.copy()
c.append(5)
print(a, c)
```

Output:

```text
[1, 2, 3, 4]
[1, 2, 3, 4] [1, 2, 3, 4, 5]
```

`b = a` makes two names for one list. Use `a.copy()` or `a[:]` for a separate copy.

## List comprehensions

A comprehension builds a new list in one readable line:

```python
squares = [n * n for n in range(1, 6)]
evens = [n for n in range(1, 11) if n % 2 == 0]
lengths = [len(word) for word in ["tea", "coffee", "milk"]]
print(squares)
print(evens)
print(lengths)
```

Output:

```text
[1, 4, 9, 16, 25]
[2, 4, 6, 8, 10]
[3, 6, 4]
```

The pattern is `[expression for item in sequence if condition]`. If a comprehension becomes
hard to read, use a normal loop.

## Summary

- Lists are ordered and mutable, written with `[ ]`.
- Index and slice like strings; methods such as `append`, `remove` and `sort` change the list.
- `b = a` shares one list; use `.copy()` for a separate copy.
- Comprehensions build lists compactly.
''',
        },
        {
            "slug": "tuples-and-sets",
            "title": "Tuples and sets",
            "minutes": 25,
            "body": r'''
## Learning objectives

- create tuples and explain how they differ from lists,
- unpack tuples,
- use sets to remove duplicates and test membership.

## Tuples

A **tuple** is an ordered collection that cannot be changed after it is created. It is written
with parentheses (the commas are what actually make a tuple):

```python
point = (3, 4)
colour = ("red", "green", "blue")
single = (7,)
print(point[0], colour[-1], len(colour))
print(type(single))
```

Output:

```text
3 blue 3
<class 'tuple'>
```

A single-item tuple needs a trailing comma: `(7,)`. Trying to assign `point[0] = 9` raises a
`TypeError`, because tuples are **immutable**.

### Why use a tuple?

- It signals that the data should not change (coordinates, dates, RGB values).
- Tuples can be dictionary keys and set members; lists cannot.
- Functions that return several values return a tuple.

### Unpacking

```python
x, y = (3, 4)
print(x + y)

name, age, city = ("Asha", 21, "Chennai")
print(name, city)

first, *others = [10, 20, 30, 40]
print(first, others)

a, b = 1, 2
a, b = b, a
print(a, b)
```

Output:

```text
7
Asha Chennai
10 [20, 30, 40]
2 1
```

A starred name collects the remaining items into a list.

### Tuple methods

```python
letters = ("a", "b", "a", "c", "a")
print(letters.count("a"))
print(letters.index("c"))
print(letters + ("d",))
```

Output:

```text
3
3
('a', 'b', 'a', 'c', 'a', 'd')
```

## Sets

A **set** is an unordered collection of **unique** items, written with braces. Use `set()` for
an empty set, because `{}` creates an empty dictionary.

```python
tags = {"python", "code", "python", "learn"}
print(len(tags))
print("code" in tags)

numbers = [3, 1, 3, 2, 1, 2, 2]
unique = set(numbers)
print(sorted(unique))
```

Output:

```text
3
True
[1, 2, 3]
```

Duplicates disappear, and the order of a set is not guaranteed (so we sort it before printing).
Membership tests on a set are very fast.

### Adding and removing

```python
languages = {"python", "java"}
languages.add("go")
languages.add("python")
languages.discard("java")
print(sorted(languages))
```

Output:

```text
['go', 'python']
```

### Set operations

```python
a = {1, 2, 3, 4}
b = {3, 4, 5, 6}
print(sorted(a | b))
print(sorted(a & b))
print(sorted(a - b))
print(sorted(a ^ b))
```

Output:

```text
[1, 2, 3, 4, 5, 6]
[3, 4]
[1, 2]
[1, 2, 5, 6]
```

`|` is union, `&` is intersection, `-` is difference and `^` is "in one but not both".

## Choosing a type

| Need | Use |
|------|-----|
| Ordered, changeable items | list |
| Ordered, fixed record | tuple |
| Unique items, fast membership | set |

## Summary

- Tuples are ordered and immutable; unpack them into variables.
- Sets keep unique items and support union, intersection and difference.
- `{}` is an empty dictionary; an empty set is `set()`.
''',
        },
        {
            "slug": "dictionaries",
            "title": "Dictionaries",
            "minutes": 30,
            "body": r'''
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
''',
        },
    ],
    "exercises": {
        "minutes": 45,
        "body": r'''
## Exercises

**1. Middle of the list.** For `nums = [10, 20, 30, 40, 50]`, print the first item, the last
item and the slice of the middle three.

**2. Remove duplicates, keep order.** Remove the duplicates from `[3, 1, 3, 2, 1, 4]` and keep
the original order of first appearance.

**3. Squares of odds.** Use a comprehension to build the list of squares of the odd numbers from
1 to 10.

**4. Swap with unpacking.** Given `pair = ("left", "right")`, unpack it and print the two values
in reverse order.

**5. Common friends.** For `a = {"Asha", "Ravi", "Meena"}` and `b = {"Ravi", "Kiran", "Meena"}`,
print the sorted list of the names in both sets and the sorted list of names in only one of them.

**6. Word frequency.** Count the words in `"to be or not to be"` with a dictionary and print the
dictionary.

**7. Lookup with default.** For `stock = {"pen": 40, "book": 12}`, print the quantity of `"bag"`,
or `0` if it is not stocked.

**8. Highest mark.** For `marks = {"Asha": 88, "Ravi": 45, "Meena": 95}`, print the name with the
highest mark.

**9. Invert a dictionary.** Swap keys and values of `{"a": 1, "b": 2, "c": 3}` with a
comprehension.

## Solutions

**1.**

```python
nums = [10, 20, 30, 40, 50]
print(nums[0], nums[-1], nums[1:4])
```

Output: `10 50 [20, 30, 40]`.

**2.**

```python
data = [3, 1, 3, 2, 1, 4]
result = []
for item in data:
    if item not in result:
        result.append(item)
print(result)
```

Output: `[3, 1, 2, 4]`. (`list(dict.fromkeys(data))` is a shorter way to do the same.)

**3.**

```python
print([n * n for n in range(1, 11) if n % 2 == 1])
```

Output: `[1, 9, 25, 49, 81]`.

**4.**

```python
pair = ("left", "right")
first, second = pair
print(second, first)
```

Output: `right left`.

**5.**

```python
a = {"Asha", "Ravi", "Meena"}
b = {"Ravi", "Kiran", "Meena"}
print(sorted(a & b))
print(sorted(a ^ b))
```

Output: `['Meena', 'Ravi']` then `['Asha', 'Kiran']`.

**6.**

```python
text = "to be or not to be"
counts = {}
for word in text.split():
    counts[word] = counts.get(word, 0) + 1
print(counts)
```

Output: `{'to': 2, 'be': 2, 'or': 1, 'not': 1}`.

**7.**

```python
stock = {"pen": 40, "book": 12}
print(stock.get("bag", 0))
```

Output: `0`.

**8.**

```python
marks = {"Asha": 88, "Ravi": 45, "Meena": 95}
print(max(marks, key=marks.get))
```

Output: `Meena`.

**9.**

```python
original = {"a": 1, "b": 2, "c": 3}
inverted = {value: key for key, value in original.items()}
print(inverted)
```

Output: `{1: 'a', 2: 'b', 3: 'c'}`.
''',
    },
    "quiz": {
        "minutes": 15,
        "body": r'''
## Multiple choice

**Q1.** Which of these is immutable?

- A. list
- B. dictionary
- C. tuple
- D. set

**Q2.** What does `[1, 2, 3, 4, 5][1:4]` return?

- A. `[1, 2, 3, 4]`
- B. `[2, 3, 4]`
- C. `[2, 3, 4, 5]`
- D. `[1, 2, 3]`

**Q3.** How do you create an empty set?

- A. `{}`
- B. `[]`
- C. `set()`
- D. `()`

**Q4.** What does `d.get("x", 0)` return if `"x"` is not a key of `d`?

- A. `None`
- B. `0`
- C. an error
- D. `"x"`

**Q5.** What is the length of `set([1, 1, 2, 2, 3])`?

- A. `5`
- B. `2`
- C. `3`
- D. `1`

**Q6.** Which method adds an item to the end of a list?

- A. `add`
- B. `append`
- C. `push`
- D. `insert_end`

## True or false

**Q7.** After `b = a` (where `a` is a list), changing `b` also changes `a`. (True / False)

**Q8.** A list can be used as a dictionary key. (True / False)

## Short answer

**Q9.** Write a list comprehension for the squares of the numbers 1 to 5.

**Q10.** Give one reason to choose a tuple instead of a list.

## Answer key

1. **C.** Tuples cannot be changed after creation.
2. **B.** Items at index 1, 2 and 3.
3. **C.** `{}` creates an empty dictionary, so use `set()`.
4. **B.** `get` returns the default value.
5. **C.** The set keeps only 1, 2 and 3.
6. **B.** `append`.
7. **True.** Both names refer to the same list; use `.copy()` for a separate list.
8. **False.** Keys must be immutable; lists are mutable. A tuple works.
9. `[n * n for n in range(1, 6)]`
10. A tuple signals fixed data, can be used as a dictionary key or set member, and is the
    natural way to return several values from a function.
''',
    },
    "cheatsheet": {
        "title": "Lists, Tuples and Dictionaries - quick reference",
        "blocks": [
            ("h", "Lists  [ ]  ordered, mutable"),
            ("c", "a = [3, 1, 2]\na.append(4)   a.insert(0, 9)   a.remove(1)   a.pop()\na.sort()   sorted(a)   a.reverse()   a.copy()\na[0]  a[-1]  a[1:3]  a[::-1]\n[n * n for n in range(5) if n % 2 == 0]"),
            ("h", "Tuples  ( )  ordered, immutable"),
            ("c", "t = (3, 4)      single = (7,)\nx, y = t       first, *rest = [1, 2, 3]\nt.count(3)   t.index(4)"),
            ("h", "Sets  { }  unique, unordered"),
            ("c", "s = {1, 2, 3}     empty = set()    # {} is a dict!\ns.add(4)   s.discard(1)\na | b   a & b   a - b   a ^ b"),
            ("h", "Dictionaries  { key: value }"),
            ("c", 'd = {"name": "Asha", "age": 21}\nd["city"] = "Chennai"     d.get("zip", 0)\nd.pop("age")   del d["name"]\nfor k, v in d.items(): ...\n{n: n * n for n in range(5)}'),
            ("h", "Choosing"),
            ("b", "List: ordered and changing. Tuple: a fixed record. Set: unique items. Dict: lookup by key."),
            ("h", "Common mistakes"),
            ("b", "b = a does not copy a list; use a.copy()."),
            ("b", "KeyError when reading a missing key; use get()."),
            ("b", "Using a list as a dictionary key (keys must be immutable)."),
            ("b", "Changing a list while looping over it."),
        ],
    },
    "reading": {
        "title": "Python Tutorial: Data Structures (python.org)",
        "url": "https://docs.python.org/3/tutorial/datastructures.html",
        "note": "This chapter of the official tutorial covers lists, tuples, sets, dictionaries, "
        "comprehensions and looping techniques in more depth.",
    },
}
