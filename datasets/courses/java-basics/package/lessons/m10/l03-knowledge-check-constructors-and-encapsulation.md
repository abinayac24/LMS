## Knowledge check

1. What is the return type of a constructor?
2. When does Java create a default constructor?
3. Why make fields `private`?
4. What does `this(name, 0)` do inside a constructor?
5. What is the difference between `static` and an instance field?
6. What does `final` mean on a field?
7. Which access modifier allows access from everywhere?

## Answer key

1. None. A constructor has no return type, not even `void`.
2. Only when the class declares no constructor of its own.
3. To protect data so that it can only change through methods that enforce rules.
4. It calls another constructor of the same class.
5. A static field is shared by the whole class; an instance field exists separately in every object.
6. It can be assigned only once and cannot be changed afterwards.
7. `public`.
