## Learning objectives

- explain local and global scope,
- write small anonymous functions with `lambda`,
- write a simple recursive function with a base case.

## Scope

Where a name is created decides where it can be used. A variable assigned inside a function is
**local**: it exists only while the function runs.

```python
def make_message():
    message = "created inside"
    return message


print(make_message())
```

Output:

```text
created inside
```

Using `message` outside the function would raise a `NameError`. A variable defined at the top
level of the file is **global** and can be read inside functions:

```python
tax_rate = 0.18


def add_tax(price):
    return price * (1 + tax_rate)


print(round(add_tax(100), 2))
```

Output:

```text
118.0
```

To *change* a global from inside a function you must declare it with `global`. That is allowed
but usually a sign that you should pass a value in and return a result instead.

```python
counter = 0


def increase():
    global counter
    counter += 1


increase()
increase()
print(counter)
```

Output:

```text
2
```

Python looks names up in the order **L**ocal, **E**nclosing function, **G**lobal, **B**uilt-in
(the LEGB rule). A local name hides a global or built-in with the same name; do not call a
variable `list` or `sum`.

## Lambda expressions

A `lambda` is a small, unnamed function written as a single expression:

```python
double = lambda x: x * 2
print(double(8))

add = lambda a, b: a + b
print(add(3, 4))
```

Output:

```text
16
7
```

Lambdas are most useful as short arguments to functions such as `sorted`, `min` and `max`:

```python
students = [("Asha", 88), ("Ravi", 72), ("Meena", 95)]
print(sorted(students, key=lambda s: s[1]))
print(max(students, key=lambda s: s[1]))
```

Output:

```text
[('Ravi', 72), ('Asha', 88), ('Meena', 95)]
('Meena', 95)
```

For anything beyond one short expression, write a normal `def`.

## Functions are values

Functions can be stored in variables and passed to other functions:

```python
def apply_twice(func, value):
    return func(func(value))


def add_three(n):
    return n + 3


print(apply_twice(add_three, 10))
```

Output:

```text
16
```

## Recursion

A **recursive** function calls itself. It needs a **base case** that stops the recursion and a
recursive case that moves toward it:

```python
def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)


print(factorial(5))


def countdown(n):
    if n == 0:
        print("Go!")
        return
    print(n)
    countdown(n - 1)


countdown(3)
```

Output:

```text
120
3
2
1
Go!
```

Without a base case the function would call itself until Python stops it with a
`RecursionError` (the default limit is about 1000 calls deep). Anything recursion can do, a
loop can do too; use recursion when the problem is naturally self-similar, such as walking
nested folders.

## Summary

- Local names live inside a function; global names live at module level. Prefer parameters and
  return values to `global`.
- `lambda args: expression` is a short anonymous function, often used with `key=`.
- Functions are ordinary values that can be passed around.
- Recursive functions need a base case.
