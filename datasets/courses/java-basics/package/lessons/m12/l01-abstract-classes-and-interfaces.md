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
