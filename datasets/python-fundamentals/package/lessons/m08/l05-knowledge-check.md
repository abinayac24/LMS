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
