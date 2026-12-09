## Learning objectives

- explain the difference between a class and an object,
- write a class with an `__init__` method, attributes and methods,
- understand `self` and the difference between instance and class attributes.

## Why classes?

So far you have used built-in types such as `str` and `list`. A **class** lets you define your
own type that bundles related **data** (attributes) with the **behaviour** that works on it
(methods). A class is a blueprint; an **object** (or *instance*) is one thing built from it.

## A first class

```python
class Student:
    def __init__(self, name, roll_no):
        self.name = name
        self.roll_no = roll_no
        self.marks = []

    def add_mark(self, mark):
        self.marks.append(mark)

    def average(self):
        if not self.marks:
            return 0
        return sum(self.marks) / len(self.marks)


asha = Student("Asha", 101)
asha.add_mark(88)
asha.add_mark(92)
print(asha.name, asha.roll_no)
print(asha.average())

ravi = Student("Ravi", 102)
print(ravi.average())
```

Output:

```text
Asha 101
90.0
0
```

Walking through it:

- `class Student:` defines the class. Class names use `CapitalizedWords`.
- `__init__` is the **initializer**. It runs automatically when you create an object with
  `Student("Asha", 101)` and sets up its attributes.
- `self` is the object the method is working on. Python passes it automatically, so you write
  `asha.add_mark(88)` but the method definition has two parameters, `self` and `mark`.
- `self.name = name` creates an **instance attribute**: every student has their own.
- `asha` and `ravi` are two separate objects with separate marks lists.

## Attributes and methods

You read and change attributes with a dot:

```python
asha = Student("Asha", 101)
asha.name = "Asha K"
asha.city = "Chennai"
print(asha.name, asha.city)
print(hasattr(asha, "city"), hasattr(asha, "phone"))
```

Output:

```text
Asha K Chennai
True False
```

Python lets you add attributes on the fly, but defining them all in `__init__` keeps classes
predictable.

## Class attributes

An attribute defined in the class body, outside any method, is shared by all instances:

```python
class Circle:
    pi = 3.14159

    def __init__(self, radius):
        self.radius = radius

    def area(self):
        return Circle.pi * self.radius ** 2


c1 = Circle(2)
c2 = Circle(5)
print(round(c1.area(), 2), round(c2.area(), 2))
print(c1.pi == c2.pi)
```

Output:

```text
12.57 78.54
True
```

## Objects are references

Like lists, objects are shared when you assign them:

```python
class Counter:
    def __init__(self):
        self.value = 0

    def increment(self):
        self.value += 1


a = Counter()
b = a
b.increment()
print(a.value)
c = Counter()
print(c.value)
```

Output:

```text
1
0
```

`b = a` does not copy the object; both names refer to the same `Counter`.

## A complete example

```python
class BankAccount:
    def __init__(self, owner, balance=0):
        self.owner = owner
        self.balance = balance

    def deposit(self, amount):
        self.balance += amount

    def withdraw(self, amount):
        if amount > self.balance:
            return False
        self.balance -= amount
        return True


account = BankAccount("Meena", 500)
account.deposit(250)
print(account.withdraw(1000))
print(account.withdraw(300))
print(account.balance)
```

Output:

```text
False
True
450
```

## Summary

- A class is a blueprint; objects are instances built from it.
- `__init__` initialises each new object; `self` refers to the current object.
- Instance attributes belong to one object; class attributes are shared.
- Methods are functions defined inside a class that work on `self`.
