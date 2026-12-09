MODULE = {
    "n": 5,
    "title": "Loops",
    "description": "Repeat work with while and for loops, generate sequences with range, and "
    "control loops with break, continue, else and nesting.",
    "concepts_description": "while loops, for loops with range, enumerate and zip, and loop "
    "control with break, continue and nested loops.",
    "concepts": [
        {
            "slug": "while-loops",
            "title": "while loops",
            "minutes": 25,
            "body": r'''
## Learning objectives

- write a `while` loop and make sure it ends,
- use a counter, an accumulator and a flag,
- recognise and avoid infinite loops.

## Repeating while a condition holds

A `while` loop runs its block again and again as long as its condition is true. The condition is
checked **before** each pass.

```python
count = 1
while count <= 5:
    print("Count is", count)
    count += 1
print("Finished")
```

Output:

```text
Count is 1
Count is 2
Count is 3
Count is 4
Count is 5
Finished
```

Every `while` loop needs three things: a starting value (`count = 1`), a condition
(`count <= 5`) and a change inside the loop that eventually makes the condition false
(`count += 1`). Forget the change and the loop never stops.

## Accumulating a result

```python
total = 0
number = 1
while number <= 100:
    total += number
    number += 1
print(total)
```

Output:

```text
5050
```

This adds 1 + 2 + ... + 100. The variable `total` is an **accumulator**.

## Counting down and halving

```python
n = 10
while n > 0:
    print(n, end=" ")
    n -= 3
print()

value = 1000
steps = 0
while value > 1:
    value //= 2
    steps += 1
print(steps)
```

Output:

```text
10 7 4 1
9
```

(There is a trailing space after the last number because `end=" "` is used.)

## Loops controlled by a flag

When you do not know in advance how many passes are needed, use a flag or a sentinel value.
Here a list of numbers stands in for values a user might type; `0` means stop:

```python
entries = [12, 7, 30, 0, 99]
position = 0
total = 0
while entries[position] != 0:
    total += entries[position]
    position += 1
print("Total before the zero:", total)
```

Output:

```text
Total before the zero: 49
```

A real program would call `input()` inside the loop and convert each answer with `int()`.

## Infinite loops

`while True:` loops forever unless something inside stops it. That is useful for menus and
servers, always together with `break` (next lesson). An accidental infinite loop happens when the
condition can never become false:

```text
n = 1
while n < 10:
    print(n)      # n never changes: this never ends
```

If a program seems stuck, press Ctrl+C in the terminal to interrupt it.

## Summary

- `while condition:` repeats while the condition is true, checking before each pass.
- Initialise, test and update the loop variable.
- Use an accumulator to build up a total.
- `while True` plus `break` handles an unknown number of repeats.
''',
        },
        {
            "slug": "for-loops-and-range",
            "title": "for loops, range, enumerate and zip",
            "minutes": 30,
            "body": r'''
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
''',
        },
        {
            "slug": "break-continue-else-nested",
            "title": "break, continue, loop else and nested loops",
            "minutes": 25,
            "body": r'''
## Learning objectives

- stop a loop early with `break` and skip an iteration with `continue`,
- understand the `else` clause of a loop,
- write nested loops, such as multiplication tables and patterns.

## break

`break` leaves the nearest loop immediately:

```python
numbers = [4, 9, 15, 22, 30]
for n in numbers:
    if n % 5 == 0:
        print("First multiple of 5:", n)
        break
```

Output:

```text
First multiple of 5: 15
```

It is the usual way to end a `while True` loop:

```python
attempts = 0
while True:
    attempts += 1
    if attempts * attempts > 50:
        break
print(attempts)
```

Output:

```text
8
```

## continue

`continue` skips the rest of the current pass and moves to the next one:

```python
for n in range(1, 11):
    if n % 3 == 0:
        continue
    print(n, end=" ")
print()
```

Output:

```text
1 2 4 5 7 8 10
```

## The else clause of a loop

A loop may have an `else` block. It runs only if the loop finished **without** hitting
`break`. It is handy for searches:

```python
number = 29
for divisor in range(2, number):
    if number % divisor == 0:
        print(number, "is not prime")
        break
else:
    print(number, "is prime")
```

Output:

```text
29 is prime
```

If the loop finds a divisor it breaks and the `else` is skipped.

## Nested loops

A loop inside a loop runs its full cycle for every pass of the outer loop:

```python
for row in range(1, 4):
    for col in range(1, 4):
        print(row * col, end="\t")
    print()
```

Output:

```text
1	2	3
2	4	6
3	6	9
```

The inner `print()` ends each row. Patterns work the same way:

```python
for i in range(1, 5):
    print("*" * i)
```

Output:

```text
*
**
***
****
```

`break` only leaves the **innermost** loop. To leave both loops at once, put them in a function
and use `return`.

## Choosing the right loop

| Situation | Use |
|-----------|-----|
| Visit every item of a sequence | `for item in sequence` |
| Repeat a known number of times | `for _ in range(n)` |
| Repeat until something changes | `while condition` |
| Menu or retry until success | `while True` with `break` |

## Summary

- `break` ends the loop; `continue` skips to the next pass.
- Loop `else` runs when no `break` happened.
- Nested loops multiply: the inner loop runs completely for each outer pass.
''',
        },
    ],
    "exercises": {
        "minutes": 45,
        "body": r'''
## Exercises

**1. Countdown.** Use a `while` loop to print 5, 4, 3, 2, 1 on one line separated by spaces,
then `Liftoff!` on the next line.

**2. Sum of evens.** Use a `for` loop and `range` to add up the even numbers from 1 to 50 and
print the total.

**3. Factorial.** Compute 6! (6 x 5 x 4 x 3 x 2 x 1) with a loop and print it.

**4. Times table.** Print the 7 times table from 7 x 1 to 7 x 10 in the form `7 x 3 = 21`.

**5. Count vowels.** Count the vowels in `"Python Fundamentals"` (ignore case) and print the
count.

**6. First negative.** For `data = [8, 3, 5, -2, 9, -7]`, print the first negative number and
its position, then stop looping. If there is none, print `none found` (use loop `else`).

**7. Skip multiples.** Print the numbers 1 to 15 that are **not** multiples of 4, on one line.

**8. Right triangle.** Print this pattern with a loop:

```text
1
12
123
1234
```

**9. Rank list.** For `names = ["Asha", "Ravi", "Meena"]` print a numbered list starting at 1.

## Solutions

**1.**

```python
n = 5
while n >= 1:
    print(n, end=" ")
    n -= 1
print()
print("Liftoff!")
```

**2.**

```python
total = 0
for n in range(2, 51, 2):
    total += n
print(total)
```

Output: `650`.

**3.**

```python
result = 1
for n in range(1, 7):
    result *= n
print(result)
```

Output: `720`.

**4.**

```python
for i in range(1, 11):
    print(f"7 x {i} = {7 * i}")
```

**5.**

```python
text = "Python Fundamentals"
count = 0
for ch in text.lower():
    if ch in "aeiou":
        count += 1
print(count)
```

Output: `5`.

**6.**

```python
data = [8, 3, 5, -2, 9, -7]
for index, value in enumerate(data):
    if value < 0:
        print(value, "at position", index)
        break
else:
    print("none found")
```

Output: `-2 at position 3`.

**7.**

```python
for n in range(1, 16):
    if n % 4 == 0:
        continue
    print(n, end=" ")
print()
```

Output: `1 2 3 5 6 7 9 10 11 13 14 15`.

**8.**

```python
for i in range(1, 5):
    line = ""
    for j in range(1, i + 1):
        line += str(j)
    print(line)
```

**9.**

```python
names = ["Asha", "Ravi", "Meena"]
for rank, name in enumerate(names, start=1):
    print(f"{rank}. {name}")
```
''',
    },
    "quiz": {
        "minutes": 15,
        "body": r'''
## Multiple choice

**Q1.** What does `list(range(2, 8, 2))` produce?

- A. `[2, 4, 6, 8]`
- B. `[2, 4, 6]`
- C. `[2, 3, 4, 5, 6, 7]`
- D. `[4, 6, 8]`

**Q2.** What does `continue` do inside a loop?

- A. ends the loop
- B. skips the rest of this pass and starts the next one
- C. restarts the program
- D. does nothing

**Q3.** When does a loop's `else` block run?

- A. every time through the loop
- B. when the loop ends without `break`
- C. only when `break` is used
- D. when the loop never runs and when it breaks

**Q4.** What does this print?

```text
for i in range(3):
    print(i, end=" ")
```

- A. `1 2 3`
- B. `0 1 2`
- C. `0 1 2 3`
- D. `3`

**Q5.** Which loop is best when you do not know in advance how many repeats are needed?

- A. `for i in range(10)`
- B. `while condition`
- C. neither can do it
- D. `for` only

**Q6.** What function gives you both the position and the value of each item in a list?

- A. `zip`
- B. `range`
- C. `enumerate`
- D. `index`

## True or false

**Q7.** `range(5)` includes the number 5. (True / False)

**Q8.** `break` inside an inner loop also stops the outer loop. (True / False)

## Short answer

**Q9.** Write a loop that prints the numbers from 10 down to 1.

**Q10.** What makes a `while` loop run forever by mistake?

## Answer key

1. **B.** Start 2, stop before 8, step 2: `[2, 4, 6]`.
2. **B.** `continue` skips to the next pass.
3. **B.** The loop `else` runs when the loop finishes without a `break`.
4. **B.** `range(3)` gives 0, 1, 2.
5. **B.** A `while` loop repeats until its condition changes.
6. **C.** `enumerate`.
7. **False.** The stop value is excluded: 0 to 4.
8. **False.** `break` only leaves the innermost loop.
9. ```python
   for n in range(10, 0, -1):
       print(n)
   ```
10. The condition never becomes false, usually because the loop variable is never updated inside
    the loop.
''',
    },
    "cheatsheet": {
        "title": "Loops - quick reference",
        "blocks": [
            ("h", "while"),
            ("c", "count = 1\nwhile count <= 5:      # test, then run\n    print(count)\n    count += 1        # update, or it never ends"),
            ("h", "for and range"),
            ("c", "for item in sequence: ...\nrange(5)          -> 0 1 2 3 4\nrange(2, 6)       -> 2 3 4 5\nrange(0, 10, 2)   -> 0 2 4 6 8\nrange(5, 0, -1)   -> 5 4 3 2 1       (stop is excluded)"),
            ("h", "enumerate and zip"),
            ("c", "for i, x in enumerate(items, start=1): ...\nfor a, b in zip(list1, list2): ...        # stops at the shortest"),
            ("h", "Loop control"),
            ("c", "break       # leave the nearest loop\ncontinue    # skip to the next pass\nfor ...:\n    ...\nelse:       # runs if the loop did NOT break\n    ..."),
            ("h", "Choosing a loop"),
            ("b", "Known sequence: for. Known count: for _ in range(n)."),
            ("b", "Until something changes: while. Menu or retry: while True plus break."),
            ("h", "Common mistakes"),
            ("b", "Forgetting to update the loop variable in a while loop (infinite loop)."),
            ("b", "Expecting range(n) to include n."),
            ("b", "Changing a list while looping over it."),
            ("b", "Expecting break to leave all nested loops."),
        ],
    },
    "reading": {
        "title": "Python Tutorial: for statements and range (python.org)",
        "url": "https://docs.python.org/3/tutorial/controlflow.html#for-statements",
        "note": "The official tutorial explains for loops, range, break, continue and loop else "
        "clauses with short examples.",
    },
}
