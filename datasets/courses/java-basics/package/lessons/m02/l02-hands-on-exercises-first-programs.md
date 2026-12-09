## Exercises

Create each program in its own file and run it.

### Exercise 1: introduce yourself
Write a class `About` that prints three lines: your name, the course name and a sentence about why you are learning Java.

### Exercise 2: a banner
Write a class `Banner` that prints exactly this, using only `System.out.println`:

```text
*****************
*  JAVA BASICS  *
*****************
```

### Exercise 3: one line, two statements
Use `print` and `println` so that the words `Learning` and `Java` appear on one line, separated by a space, followed by a new line.

### Exercise 4: formatted output
Use `printf` to print `Total: 7.50` for the value `7.5` (two decimal places).

### Exercise 5: find the error
This program does not compile. Find and fix all the errors.

```java
public class Broken {
    public static void main(String[] args) {
        system.out.println("Hi")
    }
}
```

## Worked solutions

**Exercise 1.**

```java
public class About {
    public static void main(String[] args) {
        System.out.println("Ana Reddy");
        System.out.println("Java Basics");
        System.out.println("I want to build useful applications.");
    }
}
```

**Exercise 2.**

```java
public class Banner {
    public static void main(String[] args) {
        System.out.println("*****************");
        System.out.println("*  JAVA BASICS  *");
        System.out.println("*****************");
    }
}
```

**Exercise 3.**

```java
public class OneLine {
    public static void main(String[] args) {
        System.out.print("Learning ");
        System.out.println("Java");
    }
}
```

Output: `Learning Java`

**Exercise 4.**

```java
public class Total {
    public static void main(String[] args) {
        System.out.printf("Total: %.2f%n", 7.5);
    }
}
```

Output: `Total: 7.50`

**Exercise 5.** There are two errors: `system` must be `System` (capital S) and the statement is missing its semicolon.

```java
public class Broken {
    public static void main(String[] args) {
        System.out.println("Hi");
    }
}
```
