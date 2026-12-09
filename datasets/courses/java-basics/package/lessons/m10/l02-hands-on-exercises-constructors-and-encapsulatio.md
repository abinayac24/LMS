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
