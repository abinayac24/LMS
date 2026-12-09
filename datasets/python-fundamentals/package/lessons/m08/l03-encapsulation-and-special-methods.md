## Learning objectives

- protect an object's data with naming conventions and properties,
- define `__str__`, `__repr__` and comparison methods,
- use `@classmethod` and `@staticmethod`.

## Encapsulation

**Encapsulation** means keeping an object's data and the code that works on it together, and
controlling how outsiders may change it. Python relies on conventions:

- `name` is public.
- `_name` (one underscore) means "internal, please do not touch".
- `__name` (two underscores) triggers name mangling to avoid accidental clashes in subclasses.

```python
class Account:
    def __init__(self, owner, balance):
        self.owner = owner
        self._balance = balance

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("Deposit must be positive")
        self._balance += amount

    def get_balance(self):
        return self._balance


acct = Account("Asha", 100)
acct.deposit(50)
print(acct.get_balance())
```

Output:

```text
150
```

## Properties

A **property** lets you expose a value through normal attribute syntax while still running
code, for example validation:

```python
class Temperature:
    def __init__(self, celsius):
        self.celsius = celsius

    @property
    def celsius(self):
        return self._celsius

    @celsius.setter
    def celsius(self, value):
        if value < -273.15:
            raise ValueError("Below absolute zero")
        self._celsius = value

    @property
    def fahrenheit(self):
        return self._celsius * 9 / 5 + 32


t = Temperature(25)
print(t.celsius, t.fahrenheit)
t.celsius = 100
print(t.fahrenheit)
```

Output:

```text
25 77.0
212.0
```

Callers write `t.celsius = 100`, not `t.set_celsius(100)`, but the setter still validates.
`fahrenheit` has no setter, so it is read-only.

## Special (dunder) methods

Methods with double underscores on both sides let your class work with Python's built-in
operations.

```python
class Book:
    def __init__(self, title, pages):
        self.title = title
        self.pages = pages

    def __str__(self):
        return f"{self.title} ({self.pages} pages)"

    def __repr__(self):
        return f"Book({self.title!r}, {self.pages!r})"

    def __len__(self):
        return self.pages

    def __eq__(self, other):
        return isinstance(other, Book) and self.title == other.title

    def __lt__(self, other):
        return self.pages < other.pages


a = Book("Python Basics", 320)
b = Book("Algorithms", 540)
print(a)
print(repr(a))
print(len(a))
print(a == Book("Python Basics", 100))
print(a < b)
print([str(x) for x in sorted([b, a])])
```

Output:

```text
Python Basics (320 pages)
Book('Python Basics', 320)
320
True
True
['Python Basics (320 pages)', 'Algorithms (540 pages)']
```

- `__str__` is what `print` shows; `__repr__` is the unambiguous developer view.
- `__len__` supports `len()`; `__eq__` and `__lt__` support `==` and `<` (and `sorted`).
- `__add__`, `__getitem__`, `__contains__` and many more are available.

## Class methods and static methods

```python
class Student:
    school = "Greenfield College"

    def __init__(self, name):
        self.name = name

    @classmethod
    def from_full_name(cls, full_name):
        first = full_name.split()[0]
        return cls(first)

    @staticmethod
    def is_valid_name(name):
        return name.isalpha()


s = Student.from_full_name("Asha Kumar")
print(s.name)
print(Student.is_valid_name("Asha"), Student.is_valid_name("A5ha"))
```

Output:

```text
Asha
True False
```

- A **class method** receives the class (`cls`) and is often used as an alternative
  constructor.
- A **static method** receives neither `self` nor `cls`; it is a plain function that lives in
  the class because it belongs with it.

## Summary

- Use `_name` for internal data and `@property` for validated attributes.
- `__str__`, `__repr__`, `__eq__`, `__lt__`, `__len__` integrate your class with Python.
- `@classmethod` builds alternative constructors; `@staticmethod` groups helper functions.
