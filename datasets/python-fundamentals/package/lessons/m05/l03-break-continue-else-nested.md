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
