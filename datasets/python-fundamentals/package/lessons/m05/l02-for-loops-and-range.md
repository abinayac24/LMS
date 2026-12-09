## Learning objectives

- loop over strings, lists and other sequences with `for`,
- generate numbers with `range`,
- use `enumerate` and `zip` to loop more clearly.

## Looping over a sequence

A `for` loop takes the items of a sequence one at a time:

```python
fruits = ["apple", "banana", "cherry"]
for fruit in fruits:
    print(fruit.upper())

for letter in "Hi!":
    print(letter)
```

Output:

```text
APPLE
BANANA
CHERRY
H
i
!
```

The loop variable (`fruit`, `letter`) is an ordinary name that is assigned a new item on each
pass. Use `for` whenever you know what you want to loop over; use `while` when you loop until
something happens.

## range

`range` produces a sequence of integers without building a list:

| Call | Numbers produced |
|------|------------------|
| `range(5)` | 0, 1, 2, 3, 4 |
| `range(2, 6)` | 2, 3, 4, 5 |
| `range(0, 10, 2)` | 0, 2, 4, 6, 8 |
| `range(5, 0, -1)` | 5, 4, 3, 2, 1 |

The stop value is never included.

```python
for i in range(1, 6):
    print(i, "squared is", i * i)

total = 0
for n in range(1, 101):
    total += n
print(total)

print(list(range(10, 0, -3)))
```

Output:

```text
1 squared is 1
2 squared is 4
3 squared is 9
4 squared is 16
5 squared is 25
5050
[10, 7, 4, 1]
```

## enumerate: item and position

When you need both the index and the value, do not manage a counter yourself:

```python
names = ["Asha", "Ravi", "Meena"]
for position, name in enumerate(names, start=1):
    print(f"{position}. {name}")
```

Output:

```text
1. Asha
2. Ravi
3. Meena
```

## zip: loop over two sequences together

```python
names = ["Asha", "Ravi", "Meena"]
marks = [88, 72, 95]
for name, mark in zip(names, marks):
    print(f"{name}: {mark}")
```

Output:

```text
Asha: 88
Ravi: 72
Meena: 95
```

`zip` stops at the shortest sequence.

## Building results in a loop

```python
numbers = [3, 8, 5, 12, 7]
evens = []
for n in numbers:
    if n % 2 == 0:
        evens.append(n)
print(evens)

word = "banana"
vowels = 0
for ch in word:
    if ch in "aeiou":
        vowels += 1
print(vowels)
```

Output:

```text
[8, 12]
3
```

## Looping over a dictionary

```python
prices = {"pen": 10, "book": 120}
for item in prices:
    print(item)
for item, price in prices.items():
    print(item, "costs", price)
```

Output:

```text
pen
book
pen costs 10
book costs 120
```

Dictionaries are explained in Module 7.

## Do not change a list while looping over it

Adding or removing items from the list you are iterating over leads to skipped items. Loop over
a copy (`for x in items[:]`) or build a new list instead.

## Summary

- `for item in sequence:` visits each item.
- `range(start, stop, step)` makes integer sequences; the stop value is excluded.
- `enumerate` gives index and item; `zip` pairs sequences.
- Build up results with an empty list or an accumulator variable.
