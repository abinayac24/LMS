"""Java Basics, modules 10 to 12 (constructors and encapsulation, inheritance and polymorphism, abstraction and interfaces)."""

from content_a import L

M10_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- write constructors and overload them,
- hide fields with `private` and expose them through getters and setters,
- validate data inside setters,
- use `static` members and constants.

## Constructors

A **constructor** runs when an object is created with `new`. It has the same name as the class and no return type. Use it to give a new object a valid starting state.

```java
public class Student {
    private String name;
    private int marks;

    public Student(String name, int marks) {
        this.name = name;
        this.marks = marks;
    }

    public void describe() {
        System.out.println(name + " scored " + marks);
    }

    public static void main(String[] args) {
        Student s = new Student("Ana", 82);
        s.describe();
    }
}
```

Output: `Ana scored 82`

If you write no constructor, Java supplies an empty **default constructor**. As soon as you write your own, the default one is no longer created.

## Overloaded constructors and `this(...)`

A class can have several constructors with different parameters. One constructor can call another with `this(...)` to avoid repeating code.

```java
public Student(String name) {
    this(name, 0);              // calls the two-argument constructor
}
```

`this(...)` must be the first statement in the constructor.

## Encapsulation

**Encapsulation** means keeping an object's data private and controlling access through methods. Mark fields `private` and provide public **getters** and **setters** where outside code really needs them.

```java
public class Account {
    private double balance;

    public double getBalance() {
        return balance;
    }

    public void deposit(double amount) {
        if (amount <= 0) {
            System.out.println("Deposit must be positive");
            return;
        }
        balance += amount;
    }

    public boolean withdraw(double amount) {
        if (amount <= 0 || amount > balance) {
            return false;
        }
        balance -= amount;
        return true;
    }
}
```

```java
Account a = new Account();
a.deposit(100);
System.out.println(a.withdraw(30));
System.out.println(a.withdraw(500));
System.out.println(a.getBalance());
```

Output:

```text
true
false
70.0
```

Because `balance` is private, no code outside the class can set it to a negative number. All changes pass through methods that enforce the rules. This is the main benefit: the class protects its own data.

## Access modifiers

| Modifier | Visible to |
|----------|------------|
| `private` | the same class only |
| (none) | classes in the same package |
| `protected` | same package and subclasses |
| `public` | everywhere |

A good default: fields `private`, methods `public` only when they are part of how others should use the class.

## `static` members

A `static` member belongs to the class, not to any single object. All objects share it.

```java
public class Counter {
    private static int created = 0;
    public static final int MAX = 100;     // a constant
    private final int id;

    public Counter() {
        created++;
        id = created;
    }

    public int getId() {
        return id;
    }

    public static int getCreated() {
        return created;
    }
}
```

```java
new Counter();
new Counter();
Counter third = new Counter();
System.out.println(third.getId());
System.out.println(Counter.getCreated());
```

Output:

```text
3
3
```

`final` means the value can be set once and never changed. Constants are written in `UPPER_CASE`. Call a static method through the class name: `Counter.getCreated()`.

## Key points

- Constructors set up new objects; use `this(...)` to share code between them.
- Keep fields `private` and validate changes in methods.
- `static` belongs to the class; `final` cannot be reassigned.
'''

M10_EX = r'''
## Exercises

### Exercise 1: a Product class
Create `Product` with private `name` and `price`, a constructor, getters, and a setter `setPrice` that ignores negative values.

### Exercise 2: a protected account
Extend the `Account` from the lesson with a method `transferTo(Account other, double amount)`.

### Exercise 3: a student ID generator
Give each new `Student` a unique ID starting at 1001, using a `static` counter.

### Exercise 4: immutable point
Create a `Point` class whose fields are `private final` and that has no setters. Add a method `moved(int dx, int dy)` that returns a *new* `Point`.

## Worked solutions

**Exercise 1.**

```java
public class Product {
    private String name;
    private double price;

    public Product(String name, double price) {
        this.name = name;
        setPrice(price);
    }

    public String getName() {
        return name;
    }

    public double getPrice() {
        return price;
    }

    public void setPrice(double price) {
        if (price >= 0) {
            this.price = price;
        }
    }

    public static void main(String[] args) {
        Product p = new Product("Pen", 10);
        p.setPrice(-5);
        System.out.println(p.getName() + " " + p.getPrice());
    }
}
```

Output: `Pen 10.0`

**Exercise 2.** Add this method to `Account`:

```java
public boolean transferTo(Account other, double amount) {
    if (withdraw(amount)) {
        other.deposit(amount);
        return true;
    }
    return false;
}
```

If `a` holds 70 and `b` holds 0, `a.transferTo(b, 20)` returns `true`, leaving `a` with 50.0 and `b` with 20.0.

**Exercise 3.**

```java
public class Student {
    private static int nextId = 1001;
    private final int id;
    private String name;

    public Student(String name) {
        this.name = name;
        this.id = nextId++;
    }

    public int getId() {
        return id;
    }

    public static void main(String[] args) {
        System.out.println(new Student("Ana").getId());
        System.out.println(new Student("Ravi").getId());
    }
}
```

Output:

```text
1001
1002
```

**Exercise 4.**

```java
public class Point {
    private final int x;
    private final int y;

    public Point(int x, int y) {
        this.x = x;
        this.y = y;
    }

    public Point moved(int dx, int dy) {
        return new Point(x + dx, y + dy);
    }

    @Override
    public String toString() {
        return "(" + x + ", " + y + ")";
    }

    public static void main(String[] args) {
        Point p = new Point(1, 2);
        System.out.println(p.moved(3, 4));
        System.out.println(p);
    }
}
```

Output:

```text
(4, 6)
(1, 2)
```
'''

M10_QZ = r'''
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
'''

M11_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- create subclasses with `extends`,
- call superclass constructors and methods with `super`,
- override methods,
- explain and use polymorphism, `instanceof` and casting.

## Inheritance

**Inheritance** lets one class (the **subclass**) reuse and extend another (the **superclass**). Use it for an *is-a* relationship: a `Dog` *is an* `Animal`.

![A superclass Animal with three subclasses Dog, Cat and Bird](../../files/img/inheritance.png)

```java
public class Animal {
    protected String name;

    public Animal(String name) {
        this.name = name;
    }

    public String sound() {
        return "...";
    }

    public void introduce() {
        System.out.println(name + " says " + sound());
    }
}

public class Dog extends Animal {
    public Dog(String name) {
        super(name);                // call the superclass constructor first
    }

    @Override
    public String sound() {
        return "Woof";
    }
}

public class Cat extends Animal {
    public Cat(String name) {
        super(name);
    }

    @Override
    public String sound() {
        return "Meow";
    }
}
```

The subclass gets `name` and `introduce()` for free and replaces `sound()` with its own version. This replacement is called **overriding**. `@Override` is optional but makes the compiler check that you really override something.

`super(...)` calls the superclass constructor and must be the first statement. `super.method()` calls the superclass version of a method.

## Polymorphism

A variable of the superclass type can hold any subclass object. When you call an overridden method, Java runs the version belonging to the **actual object**, decided at run time.

```java
Animal[] pets = { new Dog("Rex"), new Cat("Tom"), new Animal("Thing") };
for (Animal pet : pets) {
    pet.introduce();
}
```

Output:

```text
Rex says Woof
Tom says Meow
Thing says ...
```

The loop code never mentions `Dog` or `Cat`. You can add a `Bird` class later and this loop works unchanged. That is the power of polymorphism: code written against the general type works with every specific type.

## Overriding versus overloading

- **Overriding**: a subclass redefines an inherited method with the *same* signature.
- **Overloading**: the same name with *different* parameters, in the same class.

## `instanceof` and casting

```java
Animal a = new Dog("Rex");
if (a instanceof Dog) {
    Dog d = (Dog) a;               // cast to reach Dog-only members
    System.out.println("It is a dog: " + d.sound());
}
```

Output: `It is a dog: Woof`

A wrong cast throws a `ClassCastException`, so test with `instanceof` first.

## `super.method()` and `toString`

```java
public class LoudDog extends Dog {
    public LoudDog(String name) {
        super(name);
    }

    @Override
    public String sound() {
        return super.sound().toUpperCase() + "!";
    }
}
```

`new LoudDog("Max").introduce()` prints `Max says WOOF!`.

## `final` and the `Object` class

- A `final` class cannot be extended; a `final` method cannot be overridden.
- Every class extends `Object` automatically, which is why every object has `toString()`, `equals()` and `hashCode()`.

## When not to use inheritance

Do not extend a class just to reuse a few methods. If the relationship is not truly *is-a*, hold the other object in a field instead ("has-a"). Deep inheritance trees quickly become hard to change.

## Key points

- `extends` creates a subclass; `super(...)` calls the parent constructor.
- Overriding replaces behaviour; the object's real type decides which method runs.
- Use `instanceof` before casting down.
'''

M11_EX = r'''
## Exercises

### Exercise 1: shapes
Create a superclass `Shape` with `double area()` returning `0`. Create `Circle` (use `3.0` as pi to keep numbers simple) and `Square`. Print the areas of `Circle(2)` and `Square(5)` through a `Shape[]`.

### Exercise 2: employees
Create `Employee` with a `salary()` method returning 1000 and a subclass `Manager` that returns the base salary plus 500 using `super.salary()`.

### Exercise 3: predict the output
What does this print?

```java
Animal a = new Cat("Tom");
a.introduce();
System.out.println(a instanceof Dog);
```

## Worked solutions

**Exercise 1.**

```java
public class Shape {
    public double area() {
        return 0;
    }
}

public class Circle extends Shape {
    private double radius;

    public Circle(double radius) {
        this.radius = radius;
    }

    @Override
    public double area() {
        return 3.0 * radius * radius;
    }
}

public class Square extends Shape {
    private double side;

    public Square(double side) {
        this.side = side;
    }

    @Override
    public double area() {
        return side * side;
    }
}

public class ShapeDemo {
    public static void main(String[] args) {
        Shape[] shapes = { new Circle(2), new Square(5) };
        for (Shape s : shapes) {
            System.out.println(s.area());
        }
    }
}
```

Output:

```text
12.0
25.0
```

**Exercise 2.**

```java
public class Employee {
    public int salary() {
        return 1000;
    }
}

public class Manager extends Employee {
    @Override
    public int salary() {
        return super.salary() + 500;
    }
}
```

`new Manager().salary()` returns `1500`; `new Employee().salary()` returns `1000`.

**Exercise 3.** It prints:

```text
Tom says Meow
false
```

The object is a `Cat`, so `sound()` returns `Meow`, and a `Cat` is not a `Dog`.
'''

M11_QZ = r'''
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
'''

M12_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- declare abstract classes and abstract methods,
- define and implement interfaces,
- use default methods and constants in interfaces,
- choose between an abstract class and an interface.

## Abstract classes

An **abstract class** is a class that cannot be instantiated. It exists to be extended. It may contain **abstract methods**, which have no body and must be implemented by concrete subclasses.

```java
public abstract class Shape {
    public abstract double area();          // no body

    public void print() {                   // normal method, shared by all
        System.out.println("Area = " + area());
    }
}

public class Rect extends Shape {
    private double w, h;

    public Rect(double w, double h) {
        this.w = w;
        this.h = h;
    }

    @Override
    public double area() {
        return w * h;
    }
}
```

```java
Shape s = new Rect(3, 4);
s.print();
// new Shape();   // compile error: Shape is abstract
```

Output: `Area = 12.0`

Use an abstract class when subclasses share both **state/code** and a required behaviour.

## Interfaces

An **interface** describes *what* a type can do, with no state. A class **implements** it and must provide every method.

```java
public interface Payable {
    double amount();
}

public class Invoice implements Payable {
    public double amount() {
        return 250.0;
    }
}

public class Salary implements Payable {
    public double amount() {
        return 4000.0;
    }
}
```

Interface methods are `public abstract` by default. Now unrelated classes can be handled uniformly:

```java
Payable[] items = { new Invoice(), new Salary() };
double total = 0;
for (Payable p : items) {
    total += p.amount();
}
System.out.println(total);
```

Output: `4250.0`

## Multiple interfaces

A class can extend only one class but implement many interfaces.

```java
public interface Printable {
    void print();
}

public class Report implements Payable, Printable {
    public double amount() { return 10.0; }
    public void print() { System.out.println("Report"); }
}
```

## Default and static methods, constants

```java
public interface Greeter {
    String PREFIX = "Hello, ";                 // implicitly public static final

    String name();

    default String greet() {                   // optional shared behaviour
        return PREFIX + name();
    }

    static Greeter of(String n) {              // helper on the interface
        return () -> n;                        // a lambda; see the note below
    }
}
```

`default` methods let you add behaviour to an interface without breaking classes that already implement it. The `of` method uses a **lambda** (`() -> n`), a short way to write an implementation of an interface that has a single abstract method. You do not need to master lambdas in this course.

```java
System.out.println(Greeter.of("Ana").greet());
```

Output: `Hello, Ana`

## Abstract class or interface?

| Question | Abstract class | Interface |
|----------|----------------|-----------|
| Holds fields (state)? | yes | no (constants only) |
| How many can a class use? | one | many |
| Best for | a shared base with common code | a capability or contract |

When in doubt, start with an interface; it is more flexible.

## A real example: `Comparable`

The standard library uses interfaces everywhere. `Comparable<T>` lets objects define their natural order, which `Arrays.sort` and collections use.

```java
public class Student implements Comparable<Student> {
    private String name;
    private int marks;

    public Student(String name, int marks) {
        this.name = name;
        this.marks = marks;
    }

    @Override
    public int compareTo(Student other) {
        return Integer.compare(this.marks, other.marks);
    }

    @Override
    public String toString() {
        return name + ":" + marks;
    }
}
```

```java
Student[] list = { new Student("Ana", 82), new Student("Ravi", 75), new Student("Mia", 90) };
Arrays.sort(list);
System.out.println(Arrays.toString(list));
```

Output: `[Ravi:75, Ana:82, Mia:90]`

## Key points

- An abstract class cannot be instantiated and may hold shared code plus abstract methods.
- An interface is a contract; a class can implement several.
- Program to the interface type (`Payable`), not to the concrete class.
'''

M12_EX = r'''
## Exercises

### Exercise 1: abstract vehicle
Create an abstract class `Vehicle` with an abstract method `int wheels()` and a method `describe()` that prints `This vehicle has N wheels`. Add `Car` (4) and `Bike` (2).

### Exercise 2: an interface
Create an interface `Discountable` with `double discountedPrice()`. Implement it in `Book` (price 200, 10 percent off, written with integers or as `180.0`).

### Exercise 3: sorting
Sort an array of strings by length using `Comparator`. Words: `"pear"`, `"fig"`, `"banana"`.

## Worked solutions

**Exercise 1.**

```java
public abstract class Vehicle {
    public abstract int wheels();

    public void describe() {
        System.out.println("This vehicle has " + wheels() + " wheels");
    }
}

public class Car extends Vehicle {
    public int wheels() { return 4; }
}

public class Bike extends Vehicle {
    public int wheels() { return 2; }
}
```

`new Car().describe()` prints `This vehicle has 4 wheels`; `new Bike().describe()` prints `This vehicle has 2 wheels`.

**Exercise 2.**

```java
public interface Discountable {
    double discountedPrice();
}

public class Book implements Discountable {
    private double price = 200;

    public double discountedPrice() {
        return price - price / 10;
    }
}
```

`new Book().discountedPrice()` returns `180.0`.

**Exercise 3.**

```java
import java.util.Arrays;
import java.util.Comparator;

public class SortByLength {
    public static void main(String[] args) {
        String[] words = {"pear", "fig", "banana"};
        Arrays.sort(words, Comparator.comparingInt(String::length));
        System.out.println(Arrays.toString(words));
    }
}
```

Output: `[fig, pear, banana]`

`Comparator.comparingInt(String::length)` builds a comparator that orders strings by their length. The `String::length` form is a method reference, a compact way to name an existing method.
'''

M12_QZ = r'''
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
'''

MODULES = [
    {
        "n": 10,
        "title": "Constructors and encapsulation",
        "description": "Create objects safely with constructors, protect data with private fields, getters and setters, and share state with static and final members.",
        "learn": [L("Constructors, encapsulation and static members", 40, M10_L1)],
        "practice": L("Hands-on exercises: constructors and encapsulation", 40, M10_EX),
        "check": L("Knowledge check: constructors and encapsulation", 10, M10_QZ),
    },
    {
        "n": 11,
        "title": "Inheritance and polymorphism",
        "description": "Reuse and extend classes with inheritance, override methods, call super and let polymorphism choose behaviour at run time.",
        "learn": [L("Inheritance, overriding and polymorphism", 45, M11_L1)],
        "practice": L("Hands-on exercises: inheritance and polymorphism", 40, M11_EX),
        "check": L("Knowledge check: inheritance and polymorphism", 10, M11_QZ),
    },
    {
        "n": 12,
        "title": "Abstraction and interfaces",
        "description": "Define contracts with abstract classes and interfaces, use default methods, and sort objects with Comparable and Comparator.",
        "learn": [L("Abstract classes and interfaces", 45, M12_L1)],
        "practice": L("Hands-on exercises: abstraction and interfaces", 40, M12_EX),
        "check": L("Knowledge check: abstraction and interfaces", 10, M12_QZ),
    },
]
