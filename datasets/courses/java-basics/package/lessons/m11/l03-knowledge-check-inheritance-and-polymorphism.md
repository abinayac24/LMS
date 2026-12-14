## Knowledge check

1. Which keyword makes one class a subclass of another?
2. What does `super(name)` do in a constructor?
3. What is method overriding?
4. What is polymorphism?
5. Why use `instanceof` before a cast?
6. What does `final` on a class prevent?
7. Which class do all Java classes extend?

## Answer key

1. `extends`.
2. It calls the superclass constructor, passing `name`.
3. A subclass provides its own version of a method inherited from its superclass, with the same signature.
4. A superclass-typed variable can refer to subclass objects, and the overridden method of the real object runs.
5. To avoid a `ClassCastException` when the object is not of that type.
6. It prevents the class from being extended.
7. `Object`.
