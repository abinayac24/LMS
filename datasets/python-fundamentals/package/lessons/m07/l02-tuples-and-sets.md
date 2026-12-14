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
