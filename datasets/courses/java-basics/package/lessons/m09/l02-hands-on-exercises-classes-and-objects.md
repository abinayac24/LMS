## Exercises

### Exercise 1: a Book class
Create a class `Book` with fields `title` (String) and `pages` (int) and a method `describe()` that prints `Java Basics has 300 pages`. Create one object and call the method.

### Exercise 2: a Rectangle
Create a class `Rectangle` with `width` and `height` (both `double`) and a method `area()` that returns the area. Print the area of a 4 by 5 rectangle.

### Exercise 3: a counter
Create a class `Counter` with an `int count` field and methods `increment()` and `getCount()`. Call `increment` three times and print the count.

### Exercise 4: references
What does this code print? Explain.

```java
Rectangle r1 = new Rectangle();
r1.width = 2;
Rectangle r2 = r1;
r2.width = 10;
System.out.println(r1.width);
```

## Worked solutions

**Exercise 1.**

```java
public class Book {
    String title;
    int pages;

    void describe() {
        System.out.println(title + " has " + pages + " pages");
    }

    public static void main(String[] args) {
        Book book = new Book();
        book.title = "Java Basics";
        book.pages = 300;
        book.describe();
    }
}
```

Output: `Java Basics has 300 pages`

**Exercise 2.**

```java
public class Rectangle {
    double width;
    double height;

    double area() {
        return width * height;
    }

    public static void main(String[] args) {
        Rectangle r = new Rectangle();
        r.width = 4;
        r.height = 5;
        System.out.println(r.area());
    }
}
```

Output: `20.0`

**Exercise 3.**

```java
public class Counter {
    int count;

    void increment() {
        count++;
    }

    int getCount() {
        return count;
    }

    public static void main(String[] args) {
        Counter c = new Counter();
        c.increment();
        c.increment();
        c.increment();
        System.out.println(c.getCount());
    }
}
```

Output: `3`

**Exercise 4.** It prints `10.0`. `r2` is a copy of the reference, so both variables point at the same `Rectangle` object. Changing `width` through `r2` changes the one shared object.
