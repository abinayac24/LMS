## Exercises

**1. Positive, negative or zero.** For `n = -8`, print `positive`, `negative` or `zero`.

**2. Ticket price.** Children under 5 are free, ages 5 to 17 pay 100, ages 18 to 59 pay 250 and
ages 60 and over pay 150. For `age = 65` print the price.

**3. Grade.** Using the grading thresholds in the lesson (90 A, 75 B, 60 C, 40 D, else F),
print the grade for `marks = 40`.

**4. Login check.** Given `username = "admin"` and `password = "secret"`, print `Welcome` only
if both are correct (`"admin"` and `"secret"`), otherwise `Access denied`.

**5. Largest of three.** For `a = 14`, `b = 27`, `c = 9`, print the largest using `if`
statements only (do not use `max`).

**6. Weekend.** For `day = "Sun"`, print `weekend` if the day is Sat or Sun, otherwise
`weekday`. Use `in`.

**7. Days in month.** With `month = 2` and `leap = False` print the number of days
(31 for months 1, 3, 5, 7, 8, 10, 12; 30 for 4, 6, 9, 11; February 28 or 29). Use `match`
(Python 3.10+).

## Solutions

**1.**

```python
n = -8
if n > 0:
    print("positive")
elif n < 0:
    print("negative")
else:
    print("zero")
```

Output: `negative`.

**2.**

```python
age = 65
if age < 5:
    price = 0
elif age < 18:
    price = 100
elif age < 60:
    price = 250
else:
    price = 150
print(price)
```

Output: `150`.

**3.**

```python
marks = 40
if marks >= 90:
    grade = "A"
elif marks >= 75:
    grade = "B"
elif marks >= 60:
    grade = "C"
elif marks >= 40:
    grade = "D"
else:
    grade = "F"
print(grade)
```

Output: `D`.

**4.**

```python
username = "admin"
password = "secret"
if username == "admin" and password == "secret":
    print("Welcome")
else:
    print("Access denied")
```

Output: `Welcome`. (Real programs never store plain-text passwords; this exercise practises the
condition only.)

**5.**

```python
a, b, c = 14, 27, 9
if a >= b and a >= c:
    largest = a
elif b >= a and b >= c:
    largest = b
else:
    largest = c
print(largest)
```

Output: `27`.

**6.**

```python
day = "Sun"
if day in ("Sat", "Sun"):
    print("weekend")
else:
    print("weekday")
```

Output: `weekend`.

**7.**

```python
month = 2
leap = False
match month:
    case 1 | 3 | 5 | 7 | 8 | 10 | 12:
        days = 31
    case 4 | 6 | 9 | 11:
        days = 30
    case 2:
        days = 29 if leap else 28
    case _:
        days = None
print(days)
```

Output: `28`.
