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
