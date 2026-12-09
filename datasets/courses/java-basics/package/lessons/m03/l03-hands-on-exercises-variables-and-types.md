## Exercises

### Exercise 1: a student record
Declare variables for a student's name (`String`), age (`int`), marks (`double`) and whether they passed (`boolean`). Print them on one line in the form `Ravi, 19, 82.5, true`.

### Exercise 2: constants
Declare a `final double` called `TAX_RATE` with the value `0.25` and an `int` price of `200`. Print the tax, `price * TAX_RATE`.

### Exercise 3: casting
Convert the double `8.99` to an `int` using a cast and print it. Then print `8.99` rounded to the nearest whole number using `Math.round`.

### Exercise 4: integer or decimal division
Print the results of `10 / 4`, `10 / 4.0` and `10 % 4`. Explain each result.

### Exercise 5: swap two variables
Given `int a = 3; int b = 8;`, swap their values using a third variable and print `a` and `b`.

## Worked solutions

**Exercise 1.**

```java
public class Student {
    public static void main(String[] args) {
        String name = "Ravi";
        int age = 19;
        double marks = 82.5;
        boolean passed = true;
        System.out.println(name + ", " + age + ", " + marks + ", " + passed);
    }
}
```

Output: `Ravi, 19, 82.5, true`

**Exercise 2.**

```java
public class Tax {
    public static void main(String[] args) {
        final double TAX_RATE = 0.25;
        int price = 200;
        System.out.println(price * TAX_RATE);
    }
}
```

Output: `50.0`

**Exercise 3.**

```java
public class Cast {
    public static void main(String[] args) {
        double value = 8.99;
        System.out.println((int) value);
        System.out.println(Math.round(value));
    }
}
```

Output:

```text
8
9
```

The cast truncates the decimals; `Math.round` rounds to the nearest whole number.

**Exercise 4.** `10 / 4` is `2` (integer division drops the remainder), `10 / 4.0` is `2.5` (one operand is a `double`), and `10 % 4` is `2` (the remainder).

**Exercise 5.**

```java
public class Swap {
    public static void main(String[] args) {
        int a = 3;
        int b = 8;
        int temp = a;
        a = b;
        b = temp;
        System.out.println(a + " " + b);
    }
}
```

Output: `8 3`
