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
