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
