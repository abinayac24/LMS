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
