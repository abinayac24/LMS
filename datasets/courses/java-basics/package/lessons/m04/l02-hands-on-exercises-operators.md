## Exercises

### Exercise 1: evaluate by hand
Work out the value of each expression, then check by running it:
a. `8 + 2 * 3 - 4 / 2`
b. `(8 + 2) * (3 - 4) / 2`
c. `17 % 5 + 17 / 5`

### Exercise 2: average of three
Given `int a = 4, b = 7, c = 10;` print their average as a decimal number.

### Exercise 3: seconds to hours, minutes, seconds
Convert `3725` seconds into hours, minutes and seconds using `/` and `%`. Print `1h 2m 5s`.

### Exercise 4: temperature
Convert 100 degrees Celsius to Fahrenheit with `c * 9 / 5.0 + 32`.

### Exercise 5: even or odd
For `int n = 14;` print whether `n` is even using the `%` operator and a boolean expression.

## Worked solutions

**Exercise 1.** a = `8 + 6 - 2 = 12`. b = `10 * -1 / 2 = -10 / 2 = -5`. c = `2 + 3 = 5`.

**Exercise 2.**

```java
public class Average {
    public static void main(String[] args) {
        int a = 4, b = 7, c = 10;
        System.out.println((a + b + c) / 3.0);
    }
}
```

Output: `7.0`

**Exercise 3.**

```java
public class Clock {
    public static void main(String[] args) {
        int total = 3725;
        int hours = total / 3600;
        int minutes = (total % 3600) / 60;
        int seconds = total % 60;
        System.out.println(hours + "h " + minutes + "m " + seconds + "s");
    }
}
```

Output: `1h 2m 5s`

**Exercise 4.**

```java
public class Fahrenheit {
    public static void main(String[] args) {
        int c = 100;
        System.out.println(c * 9 / 5.0 + 32);
    }
}
```

Output: `212.0`

**Exercise 5.**

```java
public class Parity {
    public static void main(String[] args) {
        int n = 14;
        boolean even = n % 2 == 0;
        System.out.println("n is even: " + even);
    }
}
```

Output: `n is even: true`
