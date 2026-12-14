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
