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
