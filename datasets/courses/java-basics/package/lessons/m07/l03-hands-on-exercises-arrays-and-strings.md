## Exercises

### Exercise 1: largest element
Find the largest value in `{4, 9, 2, 7}` with a loop.

### Exercise 2: reverse an array
Reverse `{1, 2, 3, 4}` in place and print it with `Arrays.toString`.

### Exercise 3: count vowels
Count the vowels in the string `"education"`.

### Exercise 4: palindrome
Check whether `"level"` reads the same forwards and backwards.

### Exercise 5: matrix sum
Add up all the numbers in `{{1, 2}, {3, 4}}`.

## Worked solutions

**Exercise 1.**

```java
public class MaxValue {
    public static void main(String[] args) {
        int[] data = {4, 9, 2, 7};
        int max = data[0];
        for (int value : data) {
            if (value > max) {
                max = value;
            }
        }
        System.out.println("Max = " + max);
    }
}
```

Output: `Max = 9`

**Exercise 2.**

```java
import java.util.Arrays;

public class ReverseArray {
    public static void main(String[] args) {
        int[] a = {1, 2, 3, 4};
        for (int i = 0; i < a.length / 2; i++) {
            int temp = a[i];
            a[i] = a[a.length - 1 - i];
            a[a.length - 1 - i] = temp;
        }
        System.out.println(Arrays.toString(a));
    }
}
```

Output: `[4, 3, 2, 1]`

**Exercise 3.**

```java
public class Vowels {
    public static void main(String[] args) {
        String word = "education";
        int count = 0;
        for (int i = 0; i < word.length(); i++) {
            char c = word.charAt(i);
            if ("aeiou".indexOf(c) >= 0) {
                count++;
            }
        }
        System.out.println("Vowels: " + count);
    }
}
```

Output: `Vowels: 5`

**Exercise 4.**

```java
public class Palindrome {
    public static void main(String[] args) {
        String word = "level";
        String reversed = new StringBuilder(word).reverse().toString();
        System.out.println(word.equals(reversed));
    }
}
```

Output: `true`

**Exercise 5.**

```java
public class MatrixSum {
    public static void main(String[] args) {
        int[][] m = {{1, 2}, {3, 4}};
        int sum = 0;
        for (int[] row : m) {
            for (int value : row) {
                sum += value;
            }
        }
        System.out.println(sum);
    }
}
```

Output: `10`
