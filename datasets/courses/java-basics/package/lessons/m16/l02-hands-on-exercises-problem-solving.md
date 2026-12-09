## Exercises

Solve each problem using the method from the lesson: write an example by hand, plan the steps, code, then test with the edge cases listed.

### Exercise 1: sum of 1 to N
Return the sum of the numbers from 1 to `n`. Test with `n = 10` (expected 55) and `n = 0` (expected 0).

### Exercise 2: count vowels
Count the vowels in a sentence, ignoring case. Test with `"Hello World"` (expected 3) and `""` (expected 0).

### Exercise 3: second largest
Find the second largest value of an int array. Test with `{5, 9, 2, 7}` (expected 7).

### Exercise 4: multiplication table
Print the table of 7 from `7 x 1 = 7` to `7 x 5 = 35`.

### Exercise 5: Armstrong numbers
A three-digit number is an Armstrong number if the sum of the cubes of its digits equals the number (153 = 1 + 125 + 27). Print every Armstrong number between 100 and 999.

### Exercise 6: anagram check
Decide whether two words are anagrams of each other (same letters, any order). Test with `"listen"` and `"silent"` (true) and `"java"` and `"vava"` (false).

## Worked solutions

**Exercise 1.**

```java
static int sumTo(int n) {
    int sum = 0;
    for (int i = 1; i <= n; i++) {
        sum += i;
    }
    return sum;
}
```

`sumTo(10)` returns `55`; `sumTo(0)` returns `0` because the loop does not run.

**Exercise 2.**

```java
static int countVowels(String text) {
    int count = 0;
    for (char c : text.toLowerCase().toCharArray()) {
        if ("aeiou".indexOf(c) >= 0) {
            count++;
        }
    }
    return count;
}
```

`countVowels("Hello World")` returns `3` (e, o, o); `countVowels("")` returns `0`.

**Exercise 3.**

```java
static int secondLargest(int[] data) {
    int largest = Integer.MIN_VALUE;
    int second = Integer.MIN_VALUE;
    for (int value : data) {
        if (value > largest) {
            second = largest;
            largest = value;
        } else if (value > second && value < largest) {
            second = value;
        }
    }
    return second;
}
```

`secondLargest(new int[]{5, 9, 2, 7})` returns `7`. Trace: 5 gives largest 5; 9 gives second 5, largest 9; 2 changes nothing; 7 becomes second.

**Exercise 4.**

```java
public class Table {
    public static void main(String[] args) {
        for (int i = 1; i <= 5; i++) {
            System.out.println("7 x " + i + " = " + (7 * i));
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

**Exercise 5.**

```java
public class Armstrong {
    public static void main(String[] args) {
        for (int n = 100; n <= 999; n++) {
            int a = n / 100;
            int b = (n / 10) % 10;
            int c = n % 10;
            if (a * a * a + b * b * b + c * c * c == n) {
                System.out.println(n);
            }
        }
    }
}
```

Output:

```text
153
370
371
407
```

**Exercise 6.**

```java
import java.util.Arrays;

static boolean isAnagram(String a, String b) {
    char[] x = a.toLowerCase().toCharArray();
    char[] y = b.toLowerCase().toCharArray();
    Arrays.sort(x);
    Arrays.sort(y);
    return Arrays.equals(x, y);
}
```

`isAnagram("listen", "silent")` returns `true`; `isAnagram("java", "vava")` returns `false`. Sorting both words puts the letters in the same order when, and only when, they are anagrams.

## Stretch challenge

Pick any exercise and make it interactive: read the input with `Scanner`, validate it with `try/catch` and print a friendly message for invalid input.
