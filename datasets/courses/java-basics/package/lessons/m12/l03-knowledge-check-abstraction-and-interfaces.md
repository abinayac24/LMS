## Knowledge check

1. Can you create an object of an abstract class with `new`?
2. What is an abstract method?
3. How many classes can one class extend? How many interfaces can it implement?
4. Can an interface hold instance fields?
5. What does a `default` method in an interface provide?
6. Which interface gives objects a natural sort order?
7. When would you prefer an interface to an abstract class?

## Answer key

1. No. Abstract classes cannot be instantiated.
2. A method declared without a body that subclasses must implement.
3. One class; any number of interfaces.
4. No. Fields in an interface are constants (`public static final`).
5. A ready-made implementation that implementing classes inherit unless they override it.
6. `Comparable`.
7. When you want to define a capability that unrelated classes can share, or a class needs several contracts.
