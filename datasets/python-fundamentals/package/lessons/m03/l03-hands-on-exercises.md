## Exercises

**1. Clock.** Given `seconds = 5000`, print how many whole hours, minutes and seconds that is in
the form `1 h 23 m 20 s`.

**2. Even or odd.** For `n = 27`, print `odd` or `even` using the modulo operator and a
conditional expression.

**3. Precedence.** Predict the value of `2 + 3 * 4 ** 2 / 8 - 1`, then check it.

**4. Average.** Compute and print the average of the marks `72`, `85` and `90` rounded to one
decimal place.

**5. Leap year test.** Given `year = 2024`, print `True` if it is a leap year: divisible by 4,
and either not divisible by 100 or divisible by 400. Use one boolean expression.

**6. Valid score.** For `score = 73`, print whether the score is between 0 and 100 inclusive
using a chained comparison.

**7. Safe check.** For `items = []`, print `True` only if the list is not empty and its first
item is greater than 10, without causing an error.

**8. Membership.** For `vowels = "aeiou"` and `letter = "E"`, print whether the letter, in lower
case, is a vowel.

## Solutions

**1.**

```python
seconds = 5000
hours = seconds // 3600
minutes = (seconds % 3600) // 60
secs = seconds % 60
print(f"{hours} h {minutes} m {secs} s")
```

Output: `1 h 23 m 20 s`.

**2.**

```python
n = 27
print("even" if n % 2 == 0 else "odd")
```

Output: `odd`.

**3.** `**` first: `4 ** 2` is 16; then `3 * 16` is 48 and `48 / 8` is 6.0; then `2 + 6.0 - 1` is
`7.0`.

```python
print(2 + 3 * 4 ** 2 / 8 - 1)
```

**4.**

```python
marks = [72, 85, 90]
average = sum(marks) / len(marks)
print(round(average, 1))
```

Output: `82.3`.

**5.**

```python
year = 2024
print(year % 4 == 0 and (year % 100 != 0 or year % 400 == 0))
```

Output: `True`.

**6.**

```python
score = 73
print(0 <= score <= 100)
```

Output: `True`.

**7.**

```python
items = []
print(len(items) > 0 and items[0] > 10)
```

Output: `False`. The second part is skipped because the first is false (short-circuit).

**8.**

```python
vowels = "aeiou"
letter = "E"
print(letter.lower() in vowels)
```

Output: `True`.
