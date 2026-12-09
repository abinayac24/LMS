## Exercises

### Exercise 1: leap year
A year is a leap year if it is divisible by 4, except years divisible by 100 that are not divisible by 400. Print whether 2024, 1900 and 2000 are leap years.

### Exercise 2: largest of three
Given `int a = 12, b = 45, c = 30;` print the largest using `if` statements.

### Exercise 3: discount
A shop gives 10 percent off orders of 1000 or more and 5 percent off orders of 500 or more. Compute and print the payable amount for an order of 1200, then change the order to 600 and run it again. Use whole-number percentages.

### Exercise 4: month name
Use an arrow `switch` to print the number of days (assume a non-leap year) for a month number `m`. Try 2, 4 and 12.

### Exercise 5: triangle type
Given three sides `5, 5, 8`, print `equilateral`, `isosceles` or `scalene`.

## Worked solutions

**Exercise 1.**

```java
public class Leap {
    static boolean isLeap(int y) {
        return (y % 4 == 0 && y % 100 != 0) || y % 400 == 0;
    }

    public static void main(String[] args) {
        System.out.println(2024 + " " + isLeap(2024));
        System.out.println(1900 + " " + isLeap(1900));
        System.out.println(2000 + " " + isLeap(2000));
    }
}
```

Output:

```text
2024 true
1900 false
2000 true
```

(The helper `isLeap` is a method; methods are covered in module 8.)

**Exercise 2.**

```java
public class Largest {
    public static void main(String[] args) {
        int a = 12, b = 45, c = 30;
        int largest = a;
        if (b > largest) {
            largest = b;
        }
        if (c > largest) {
            largest = c;
        }
        System.out.println("Largest: " + largest);
    }
}
```

Output: `Largest: 45`

**Exercise 3.**

```java
public class Discount {
    public static void main(String[] args) {
        int order = 1200;            // change to 600 and run again
        int percent = 0;
        if (order >= 1000) {
            percent = 10;
        } else if (order >= 500) {
            percent = 5;
        }
        System.out.println(order + " -> " + (order - order * percent / 100));
    }
}
```

Output: `1200 -> 1080`. With `order = 600` the output is `600 -> 570`.

**Exercise 4.**

```java
public class Days {
    public static void main(String[] args) {
        int m = 4;                   // try 2 and 12 as well
        int days = switch (m) {
            case 2 -> 28;
            case 4, 6, 9, 11 -> 30;
            default -> 31;
        };
        System.out.println("Month " + m + ": " + days);
    }
}
```

Output: `Month 4: 30`. With `m = 2` it prints `Month 2: 28`, and with `m = 12` it prints `Month 12: 31`.

**Exercise 5.**

```java
public class Triangle {
    public static void main(String[] args) {
        int a = 5, b = 5, c = 8;
        if (a == b && b == c) {
            System.out.println("equilateral");
        } else if (a == b || b == c || a == c) {
            System.out.println("isosceles");
        } else {
            System.out.println("scalene");
        }
    }
}
```

Output: `isosceles`
