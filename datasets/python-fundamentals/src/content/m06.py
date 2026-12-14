MODULE = {
    "n": 6,
    "title": "Functions",
    "description": "Package code into reusable functions: parameters, return values, default "
    "and keyword arguments, *args and **kwargs, scope, lambda expressions and recursion.",
    "concepts_description": "Defining and calling functions, flexible arguments, and scope, "
    "lambda and recursion.",
    "concepts": [
        {
            "slug": "defining-and-calling",
            "title": "Defining and calling functions",
            "minutes": 25,
            "body": r'''
## Learning objectives

- define a function with `def` and call it,
- pass information in with parameters and get results back with `return`,
- document a function with a docstring.

## Why functions?

A **function** is a named, reusable block of code. Functions let you write something once and
use it many times, give pieces of a program a clear name, and test small parts on their own. You
have already used built-in functions such as `print`, `len` and `range`.

## Defining a function

```python
def greet():
    print("Hello from a function")


greet()
greet()
```

Output:

```text
Hello from a function
Hello from a function
```

`def` starts the definition, followed by the name, parentheses and a colon. The indented lines
are the **body**. Defining a function does not run it; calling `greet()` does.

## Parameters and arguments

Parameters are names the function uses for the values passed in. The values you pass when you
call it are **arguments**.

```python
def greet_person(name):
    print(f"Hello, {name}!")


greet_person("Asha")
greet_person("Ravi")
```

Output:

```text
Hello, Asha!
Hello, Ravi!
```

## Returning a value

`print` shows something on the screen; `return` hands a value back to the caller so it can be
stored or used in a larger expression.

```python
def square(number):
    return number * number


result = square(7)
print(result)
print(square(3) + square(4))
```

Output:

```text
49
25
```

`return` ends the function immediately. A function with no `return` gives back `None`.

```python
def no_result():
    x = 1


print(no_result())
```

Output:

```text
None
```

## Returning several values

A function can return several values separated by commas. Python packs them into a tuple, and
you can unpack them:

```python
def min_max(values):
    return min(values), max(values)


lowest, highest = min_max([4, 9, 1, 7])
print(lowest, highest)
```

Output:

```text
1 9
```

## A realistic example

```python
def average(numbers):
    """Return the mean of a non-empty list of numbers."""
    return sum(numbers) / len(numbers)


def grade(mark):
    """Return a letter grade for a mark from 0 to 100."""
    if mark >= 75:
        return "A"
    if mark >= 50:
        return "B"
    return "C"


marks = [82, 64, 91, 45]
mean = average(marks)
print(f"Average {mean:.2f} -> grade {grade(mean)}")
```

Output:

```text
Average 70.50 -> grade B
```

The text in triple quotes right after the `def` line is a **docstring**. It documents what the
function does and is shown by `help(average)`.

## Good habits

- Give functions verb-style names in `snake_case`: `calculate_total`, `is_even`.
- Keep each function focused on one job.
- Prefer `return` over `print` inside functions so results can be reused and tested.
- Define a function before the line that calls it runs.

## Summary

- `def name(parameters):` defines; `name(arguments)` calls.
- `return` gives a value back and ends the function; no `return` means `None`.
- Return several values as a tuple and unpack them.
- Add a docstring to explain the purpose.
''',
        },
        {
            "slug": "arguments-defaults-args-kwargs",
            "title": "Arguments: defaults, keywords, *args and **kwargs",
            "minutes": 30,
            "body": r'''
## Learning objectives

- call functions with positional and keyword arguments,
- give parameters default values,
- accept any number of arguments with `*args` and `**kwargs`,
- avoid the mutable-default-argument trap.

## Positional and keyword arguments

```python
def describe_pet(animal, name):
    return f"{name} is a {animal}"


print(describe_pet("dog", "Rex"))
print(describe_pet(name="Tom", animal="cat"))
```

Output:

```text
Rex is a dog
Tom is a cat
```

Positional arguments are matched by order. Keyword arguments are matched by name, so their
order does not matter, and they make calls easier to read. Positional arguments must come first.

## Default values

A default makes a parameter optional:

```python
def power(base, exponent=2):
    return base ** exponent


print(power(5))
print(power(2, 10))
print(power(exponent=3, base=2))
```

Output:

```text
25
1024
8
```

Parameters with defaults must come after those without.

## The mutable default trap

Default values are created once, when the function is defined. A default list or dictionary is
therefore shared between calls:

```python
def add_item(item, basket=[]):
    basket.append(item)
    return basket


print(add_item("pen"))
print(add_item("book"))
```

Output:

```text
['pen']
['pen', 'book']
```

That is rarely what you want. Use `None` and create the list inside:

```python
def add_item(item, basket=None):
    if basket is None:
        basket = []
    basket.append(item)
    return basket


print(add_item("pen"))
print(add_item("book"))
```

Output:

```text
['pen']
['book']
```

## *args: any number of positional arguments

A parameter written `*args` collects extra positional arguments into a **tuple**:

```python
def total(*numbers):
    return sum(numbers)


print(total(1, 2, 3))
print(total(10, 20, 30, 40))
print(total())
```

Output:

```text
6
100
0
```

## **kwargs: any number of keyword arguments

`**kwargs` collects extra keyword arguments into a **dictionary**:

```python
def show_profile(name, **details):
    print(name)
    for key, value in details.items():
        print(f"  {key}: {value}")


show_profile("Asha", city="Chennai", role="Student")
```

Output:

```text
Asha
  city: Chennai
  role: Student
```

## Unpacking when calling

`*` and `**` also work on the calling side:

```python
numbers = [3, 4]
print(power(*numbers))

options = {"base": 2, "exponent": 5}
print(power(**options))
```

Output:

```text
81
32
```

## Keyword-only parameters

Parameters placed after `*` must be given by name, which prevents mix-ups:

```python
def connect(host, *, port=80, secure=False):
    return f"{host}:{port} secure={secure}"


print(connect("example.org", port=443, secure=True))
```

Output:

```text
example.org:443 secure=True
```

## Summary

- Positional arguments go by order, keyword arguments by name.
- Defaults make parameters optional; never use a list or dict as a default, use `None`.
- `*args` gathers extra positional arguments into a tuple; `**kwargs` gathers keyword
  arguments into a dictionary.
- Parameters after `*` are keyword-only.
''',
        },
        {
            "slug": "scope-lambda-recursion",
            "title": "Scope, lambda expressions and recursion",
            "minutes": 30,
            "body": r'''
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
''',
        },
    ],
    "exercises": {
        "minutes": 45,
        "body": r'''
## Exercises

**1. is_even.** Write `is_even(n)` that returns `True` for even numbers. Test it with 10 and 7.

**2. Rectangle.** Write `rectangle(width, height=1)` that returns the area. Print
`rectangle(4, 5)` and `rectangle(6)`.

**3. Min and max.** Write `stats(numbers)` returning the smallest, largest and average of a
list. Print the three values for `[4, 8, 15, 16, 23, 42]`.

**4. Total with extras.** Write `total_price(*prices, tax=0)` that returns the sum of all prices
plus tax as a fraction (for example `tax=0.1` adds 10 percent). Print
`total_price(100, 50, tax=0.1)`.

**5. Titles.** Write `fix_name(name)` that returns the name stripped and in title case.
Print `fix_name("  mEENA kumar ")`.

**6. Count words.** Write `word_count(text)` that returns the number of words in a sentence
and test it on `"to be or not to be"`.

**7. Sort by length.** Sort `["pear", "fig", "banana", "kiwi"]` by word length using `sorted`
and a lambda.

**8. Recursion.** Write a recursive `power_of_two(n)` that returns `2` raised to `n` for
`n >= 0` (without using `**`).

## Solutions

**1.**

```python
def is_even(n):
    return n % 2 == 0


print(is_even(10), is_even(7))
```

Output: `True False`.

**2.**

```python
def rectangle(width, height=1):
    return width * height


print(rectangle(4, 5))
print(rectangle(6))
```

Output: `20` then `6`.

**3.**

```python
def stats(numbers):
    return min(numbers), max(numbers), sum(numbers) / len(numbers)


low, high, mean = stats([4, 8, 15, 16, 23, 42])
print(low, high, mean)
```

Output: `4 42 18.0`.

**4.**

```python
def total_price(*prices, tax=0):
    return sum(prices) * (1 + tax)


print(round(total_price(100, 50, tax=0.1), 2))
```

Output: `165.0`.

**5.**

```python
def fix_name(name):
    return name.strip().title()


print(fix_name("  mEENA kumar "))
```

Output: `Meena Kumar`.

**6.**

```python
def word_count(text):
    return len(text.split())


print(word_count("to be or not to be"))
```

Output: `6`.

**7.**

```python
words = ["pear", "fig", "banana", "kiwi"]
print(sorted(words, key=lambda w: len(w)))
```

Output: `['fig', 'pear', 'kiwi', 'banana']`. The sort is stable, so `pear` stays before `kiwi`.

**8.**

```python
def power_of_two(n):
    if n == 0:
        return 1
    return 2 * power_of_two(n - 1)


print(power_of_two(10))
```

Output: `1024`.
''',
    },
    "quiz": {
        "minutes": 15,
        "body": r'''
## Multiple choice

**Q1.** Which keyword defines a function?

- A. `function`
- B. `define`
- C. `def`
- D. `func`

**Q2.** What does a function return if it has no `return` statement?

- A. `0`
- B. an empty string
- C. `None`
- D. an error is raised

**Q3.** What type does `*args` create inside the function?

- A. list
- B. tuple
- C. dictionary
- D. set

**Q4.** Given `def f(a, b=10): return a + b`, what is `f(5)`?

- A. `5`
- B. `10`
- C. `15`
- D. an error

**Q5.** What is the output of `print((lambda x: x + 1)(4))`?

- A. `4`
- B. `5`
- C. `x + 1`
- D. an error

**Q6.** What does every recursive function need?

- A. a global variable
- B. a `while` loop
- C. a base case
- D. `*args`

## True or false

**Q7.** A variable created inside a function can be used after the function has ended.
(True / False)

**Q8.** `def add(item, basket=[])` is a safe way to create an empty list for every call.
(True / False)

## Short answer

**Q9.** Write a function `cube(n)` that returns `n` cubed.

**Q10.** What is the difference between a parameter and an argument?

## Answer key

1. **C.** `def`.
2. **C.** `None`.
3. **B.** `*args` is a tuple.
4. **C.** `b` defaults to 10, so the result is 15.
5. **B.** The lambda adds 1 to 4.
6. **C.** A base case stops the recursion.
7. **False.** Local names disappear when the function returns.
8. **False.** The default list is created once and shared between calls; use `None` instead.
9. ```python
   def cube(n):
       return n ** 3
   ```
10. A parameter is the name in the function definition; an argument is the actual value passed
    when the function is called.
''',
    },
    "cheatsheet": {
        "title": "Functions - quick reference",
        "blocks": [
            ("h", "Define and call"),
            ("c", 'def area(width, height=1):\n    """Return the area of a rectangle."""\n    return width * height\n\narea(4, 5)         # positional\narea(height=5, width=4)   # keyword'),
            ("h", "return"),
            ("b", "return sends a value back and ends the function. No return means None."),
            ("b", "return a, b returns a tuple; unpack with x, y = func()."),
            ("h", "Flexible arguments"),
            ("c", "def f(*args): ...        # args is a tuple\ndef g(**kwargs): ...      # kwargs is a dict\ndef h(a, *, key=1): ...   # key must be named\nf(*my_list)   g(**my_dict)   # unpack when calling"),
            ("h", "Defaults"),
            ("c", "def add(item, basket=None):\n    if basket is None:\n        basket = []"),
            ("b", "Never use [] or {} as a default value: it is shared between calls."),
            ("h", "Scope and lambda"),
            ("c", "# LEGB: Local, Enclosing, Global, Built-in\nsorted(items, key=lambda x: x[1])"),
            ("h", "Recursion"),
            ("c", "def factorial(n):\n    if n <= 1:          # base case\n        return 1\n    return n * factorial(n - 1)"),
            ("h", "Common mistakes"),
            ("b", "Printing instead of returning a result."),
            ("b", "Forgetting parentheses when calling: greet vs greet()."),
            ("b", "Missing base case: RecursionError."),
        ],
    },
    "reading": {
        "title": "Python Tutorial: Defining functions and more on defining functions (python.org)",
        "url": "https://docs.python.org/3/tutorial/controlflow.html#defining-functions",
        "note": "The official tutorial covers defining functions, default values, keyword "
        "arguments, *args, **kwargs, lambda expressions and documentation strings.",
    },
}
