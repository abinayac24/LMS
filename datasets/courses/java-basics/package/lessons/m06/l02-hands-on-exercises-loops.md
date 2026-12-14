## Exercises

### Exercise 1: sum of even numbers
Print the sum of the even numbers from 1 to 10.

### Exercise 2: multiplication table
Print the table of 7 from `7 x 1 = 7` to `7 x 5 = 35`.

### Exercise 3: digits
For `int n = 1234;` use a `while` loop with `% 10` and `/ 10` to print the sum of the digits.

### Exercise 4: reverse a number
Reverse `1234` into `4321` with a loop.

### Exercise 5: right triangle of numbers
Print this pattern with nested loops:

```text
1
12
123
1234
```

## Worked solutions

**Exercise 1.**

```java
public class EvenSum {
    public static void main(String[] args) {
        int sum = 0;
        for (int i = 2; i <= 10; i += 2) {
            sum += i;
        }
        System.out.println(sum);
    }
}
```

Output: `30`

**Exercise 2.**

```java
public class Table {
    public static void main(String[] args) {
        for (int i = 1; i <= 5; i++) {
            System.out.println("7 x " + i + " = " + 7 * i);
        }
    }
}
```

Output:

```text
7 x 1 = 7
7 x 2 = 14
7 x 3 = 21
7 x 4 = 28
7 x 5 = 35
```

**Exercise 3.**

```java
public class DigitSum {
    public static void main(String[] args) {
        int n = 1234;
        int sum = 0;
        while (n > 0) {
            sum += n % 10;
            n /= 10;
        }
        System.out.println(sum);
    }
}
```

Output: `10`

**Exercise 4.**

```java
public class Reverse {
    public static void main(String[] args) {
        int n = 1234;
        int reversed = 0;
        while (n > 0) {
            reversed = reversed * 10 + n % 10;
            n /= 10;
        }
        System.out.println(reversed);
    }
}
```

Output: `4321`

**Exercise 5.**

```java
public class NumberTriangle {
    public static void main(String[] args) {
        for (int row = 1; row <= 4; row++) {
            for (int col = 1; col <= row; col++) {
                System.out.print(col);
            }
            System.out.println();
        }
    }
}
```
