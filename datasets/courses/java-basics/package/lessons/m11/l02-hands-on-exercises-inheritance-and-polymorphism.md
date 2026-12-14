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
