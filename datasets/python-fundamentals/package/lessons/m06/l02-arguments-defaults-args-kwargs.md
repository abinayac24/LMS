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
