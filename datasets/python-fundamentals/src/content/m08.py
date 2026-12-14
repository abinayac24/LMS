MODULE = {
    "n": 8,
    "title": "Object-Oriented Programming",
    "description": "Model real-world things with classes and objects: attributes, methods, "
    "inheritance, polymorphism, encapsulation, properties and special methods.",
    "concepts_description": "Classes and objects, inheritance and polymorphism, and "
    "encapsulation with special methods.",
    "concepts": [
        {
            "slug": "classes-and-objects",
            "title": "Classes and objects",
            "minutes": 30,
            "body": r'''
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
''',
        },
        {
            "slug": "inheritance-and-polymorphism",
            "title": "Inheritance and polymorphism",
            "minutes": 30,
            "body": r'''
## Learning objectives

- create a subclass that reuses and extends a parent class,
- override methods and call the parent with `super()`,
- explain polymorphism and use `isinstance`.

## Inheritance

**Inheritance** lets a new class (the *child* or subclass) take over the attributes and methods
of an existing class (the *parent* or base class) and add or change things.

```python
class Person:
    def __init__(self, name):
        self.name = name

    def introduce(self):
        return f"Hi, I am {self.name}"


class Teacher(Person):
    def __init__(self, name, subject):
        super().__init__(name)
        self.subject = subject

    def teach(self):
        return f"{self.name} teaches {self.subject}"


t = Teacher("Dr. Rao", "Physics")
print(t.introduce())
print(t.teach())
print(isinstance(t, Teacher), isinstance(t, Person))
```

Output:

```text
Hi, I am Dr. Rao
Dr. Rao teaches Physics
True True
```

- `class Teacher(Person)` means Teacher inherits from Person.
- `super().__init__(name)` calls the parent initializer so `name` is still set up.
- A `Teacher` **is a** `Person`, so `isinstance(t, Person)` is true. Use inheritance when the
  sentence "X is a Y" is natural.

## Overriding methods

A child can replace a parent method by defining one with the same name:

```python
class Animal:
    def __init__(self, name):
        self.name = name

    def speak(self):
        return "..."


class Dog(Animal):
    def speak(self):
        return "Woof"


class Cat(Animal):
    def speak(self):
        return "Meow"


print(Animal("Generic").speak())
print(Dog("Rex").speak())
print(Cat("Tom").speak())
```

Output:

```text
...
Woof
Meow
```

A subclass can also extend the parent method by calling `super().speak()` and adding to the
result.

## Polymorphism

**Polymorphism** means "many forms": different classes offer the same method name, so code can
treat them uniformly without checking which class each object is.

```python
animals = [Dog("Rex"), Cat("Tom"), Animal("Generic")]
for animal in animals:
    print(f"{animal.name}: {animal.speak()}")
```

Output:

```text
Rex: Woof
Tom: Meow
Generic: ...
```

The loop does not care about the exact class, only that every object has a `speak` method.

## A shapes example

```python
class Shape:
    def area(self):
        raise NotImplementedError("Subclasses must implement area()")

    def describe(self):
        return f"{type(self).__name__} with area {self.area():.2f}"


class Rectangle(Shape):
    def __init__(self, width, height):
        self.width = width
        self.height = height

    def area(self):
        return self.width * self.height


class Circle(Shape):
    def __init__(self, radius):
        self.radius = radius

    def area(self):
        return 3.14159 * self.radius ** 2


for shape in [Rectangle(3, 4), Circle(2)]:
    print(shape.describe())
```

Output:

```text
Rectangle with area 12.00
Circle with area 12.57
```

`Shape` defines the common interface; `describe` is inherited unchanged and calls whichever
`area` the object has.

## Composition: "has a"

Inheritance is not always the answer. When one object *has* another, store it as an attribute:

```python
class Engine:
    def start(self):
        return "Engine started"


class Car:
    def __init__(self):
        self.engine = Engine()

    def start(self):
        return self.engine.start()


print(Car().start())
```

Output:

```text
Engine started
```

Prefer composition for "has a" relationships and keep inheritance hierarchies shallow.

## Summary

- A subclass inherits from a parent: `class Child(Parent):`.
- `super()` reaches the parent's methods; overriding replaces them.
- Polymorphism lets different classes be used through the same method names.
- Use inheritance for "is a", composition for "has a".
''',
        },
        {
            "slug": "encapsulation-and-special-methods",
            "title": "Encapsulation, properties and special methods",
            "minutes": 35,
            "body": r'''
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
''',
        },
    ],
    "exercises": {
        "minutes": 50,
        "body": r'''
## Exercises

**1. Rectangle class.** Write a `Rectangle` class with `width` and `height`, and methods
`area()` and `perimeter()`. Print both for a 4 by 6 rectangle.

**2. Counter.** Write a `Counter` class with `increment()`, `decrement()` and a `value`
attribute starting at 0. Increment three times, decrement once and print the value.

**3. Inheritance.** Create a `Vehicle` class with `brand` and a method `describe()`. Create a
subclass `Car` that also stores `doors` and overrides `describe()` to include it. Print the
description of `Car("Tata", 4)`.

**4. Polymorphism.** Write classes `Dog` and `Cat` with a `sound()` method returning `"Woof"`
and `"Meow"`. Loop over `[Dog(), Cat()]` and print each sound.

**5. Printable.** Give the class `Point(x, y)` a `__str__` that returns `(x, y)` and an
`__eq__` so that two points with the same coordinates are equal.

**6. Safe account.** Write a `BankAccount` with a private-style `_balance`. `withdraw` must
raise `ValueError` if the amount is more than the balance. Show a successful withdrawal and a
failing one (catch the error and print its message).

**7. Property.** Write a `Circle` with `radius` and a read-only property `area` that returns
`3.14159 * radius ** 2` (rounded in the printed output to 2 decimals).

## Solutions

**1.**

```python
class Rectangle:
    def __init__(self, width, height):
        self.width = width
        self.height = height

    def area(self):
        return self.width * self.height

    def perimeter(self):
        return 2 * (self.width + self.height)


r = Rectangle(4, 6)
print(r.area(), r.perimeter())
```

Output: `24 20`.

**2.**

```python
class Counter:
    def __init__(self):
        self.value = 0

    def increment(self):
        self.value += 1

    def decrement(self):
        self.value -= 1


c = Counter()
c.increment()
c.increment()
c.increment()
c.decrement()
print(c.value)
```

Output: `2`.

**3.**

```python
class Vehicle:
    def __init__(self, brand):
        self.brand = brand

    def describe(self):
        return f"Vehicle by {self.brand}"


class Car(Vehicle):
    def __init__(self, brand, doors):
        super().__init__(brand)
        self.doors = doors

    def describe(self):
        return f"Car by {self.brand} with {self.doors} doors"


print(Car("Tata", 4).describe())
```

Output: `Car by Tata with 4 doors`.

**4.**

```python
class Dog:
    def sound(self):
        return "Woof"


class Cat:
    def sound(self):
        return "Meow"


for pet in [Dog(), Cat()]:
    print(pet.sound())
```

**5.**

```python
class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def __str__(self):
        return f"({self.x}, {self.y})"

    def __eq__(self, other):
        return isinstance(other, Point) and (self.x, self.y) == (other.x, other.y)


p = Point(2, 3)
print(p)
print(p == Point(2, 3), p == Point(3, 2))
```

Output: `(2, 3)` then `True False`.

**6.**

```python
class BankAccount:
    def __init__(self, balance):
        self._balance = balance

    def withdraw(self, amount):
        if amount > self._balance:
            raise ValueError("Insufficient funds")
        self._balance -= amount
        return self._balance


acct = BankAccount(500)
print(acct.withdraw(200))
try:
    acct.withdraw(1000)
except ValueError as error:
    print("Error:", error)
```

Output: `300` then `Error: Insufficient funds`.

**7.**

```python
class Circle:
    def __init__(self, radius):
        self.radius = radius

    @property
    def area(self):
        return 3.14159 * self.radius ** 2


print(round(Circle(3).area, 2))
```

Output: `28.27`.
''',
    },
    "quiz": {
        "minutes": 20,
        "body": r'''
## Multiple choice

**Q1.** What is a class?

- A. a single object
- B. a blueprint for creating objects
- C. a kind of loop
- D. a built-in function

**Q2.** What does `self` refer to inside a method?

- A. the class
- B. the parent class
- C. the object the method is called on
- D. the module

**Q3.** Which method runs automatically when a new object is created?

- A. `__new_object__`
- B. `__start__`
- C. `__init__`
- D. `__create__`

**Q4.** What does `super().__init__(name)` do in a subclass?

- A. creates a new class
- B. calls the parent class's initializer
- C. deletes the parent
- D. imports `name`

**Q5.** Which decorator turns a method into an attribute-like value?

- A. `@classmethod`
- B. `@staticmethod`
- C. `@property`
- D. `@attribute`

**Q6.** Which special method controls what `print(obj)` shows?

- A. `__repr__` only
- B. `__str__`
- C. `__show__`
- D. `__print__`

## True or false

**Q7.** `b = a` creates a new, independent copy of the object `a`. (True / False)

**Q8.** Polymorphism means different classes can respond to the same method name in their own
way. (True / False)

## Short answer

**Q9.** What is the difference between an instance attribute and a class attribute?

**Q10.** When would you use composition instead of inheritance?

## Answer key

1. **B.** A class is a blueprint; objects are built from it.
2. **C.** `self` is the object the method is working on.
3. **C.** `__init__` initialises a new object.
4. **B.** It calls the parent class's initializer.
5. **C.** `@property`.
6. **B.** `__str__` (falls back to `__repr__` if missing).
7. **False.** It makes a second name for the same object.
8. **True.** That is polymorphism.
9. An instance attribute belongs to one object (usually set in `__init__` through `self`); a
   class attribute is defined in the class body and shared by all instances.
10. When the relationship is "has a" rather than "is a": for example a car has an engine, so
    the car stores an engine object instead of inheriting from it.
''',
    },
    "cheatsheet": {
        "title": "Object-Oriented Programming - quick reference",
        "blocks": [
            ("h", "Class basics"),
            ("c", "class Student:\n    school = \"Greenfield\"       # class attribute (shared)\n    def __init__(self, name):      # initializer\n        self.name = name           # instance attribute\n    def greet(self):               # method\n        return f\"Hi, {self.name}\"\n\ns = Student(\"Asha\")   s.greet()"),
            ("h", "Inheritance"),
            ("c", "class Teacher(Person):\n    def __init__(self, name, subject):\n        super().__init__(name)\n        self.subject = subject\nisinstance(t, Person)   # True"),
            ("b", "Override by redefining a method; call the parent with super()."),
            ("h", "Encapsulation"),
            ("c", "self._internal = 1      # convention: internal\n@property\ndef area(self): ...      # read as obj.area\n@area.setter\ndef area(self, v): ...   # validate on write"),
            ("h", "Special methods"),
            ("c", "__init__  __str__  __repr__  __len__\n__eq__  __lt__  __add__  __getitem__  __contains__"),
            ("h", "classmethod and staticmethod"),
            ("c", "@classmethod\ndef from_text(cls, text): return cls(...)\n@staticmethod\ndef is_valid(x): ..."),
            ("h", "Common mistakes"),
            ("b", "Forgetting self in a method definition or when using an attribute."),
            ("b", "Thinking b = a copies an object."),
            ("b", "Forgetting super().__init__() in a subclass initializer."),
            ("b", "Using a mutable class attribute (list) when each object needs its own."),
        ],
    },
    "reading": {
        "title": "Python Tutorial: Classes (python.org)",
        "url": "https://docs.python.org/3/tutorial/classes.html",
        "note": "The Classes chapter of the official tutorial covers scopes, class definitions, "
        "instance objects, inheritance and private variables.",
    },
}
