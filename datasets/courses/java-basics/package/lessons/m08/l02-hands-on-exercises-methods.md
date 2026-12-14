## Exercises

### Exercise 1: prime numbers
Write `static boolean isPrime(int n)` and test it with 17 and 18.

### Exercise 2: maximum of three
Write `static int max3(int a, int b, int c)`. Test with `(3, 9, 5)`.

### Exercise 3: power
Write `static long power(int base, int exponent)` with a loop (no `Math.pow`). Test with `(2, 5)`.

### Exercise 4: reverse a string
Write `static String reverse(String s)` and test it with `"java"`.

### Exercise 5: countdown
Write a recursive method that prints `3`, `2`, `1`, `Go!`.

## Worked solutions

All solutions are placed in one class `Utils`:

```java
public class Utils {
    static boolean isPrime(int n) {
        if (n < 2) {
            return false;
        }
        for (int i = 2; i * i <= n; i++) {
            if (n % i == 0) {
                return false;
            }
        }
        return true;
    }

    static int max3(int a, int b, int c) {
        return Math.max(a, Math.max(b, c));
    }

    static long power(int base, int exponent) {
        long result = 1;
        for (int i = 0; i < exponent; i++) {
            result *= base;
        }
        return result;
    }

    static String reverse(String s) {
        return new StringBuilder(s).reverse().toString();
    }

    static void countdown(int n) {
        if (n == 0) {
            System.out.println("Go!");
            return;
        }
        System.out.println(n);
        countdown(n - 1);
    }

    public static void main(String[] args) {
        System.out.println(isPrime(17));
        System.out.println(isPrime(18));
        System.out.println(max3(3, 9, 5));
        System.out.println(power(2, 5));
        System.out.println(reverse("java"));
        countdown(3);
    }
}
```

Output:

```text
true
false
9
32
avaj
3
2
1
Go!
```
