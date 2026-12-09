## Exercises

### Exercise 1: safe division
Write `static int safeDivide(int a, int b)` that returns `-1` instead of crashing when `b` is zero.

### Exercise 2: parse with a default
Write `static int parseOrDefault(String s, int fallback)` that returns the number in `s`, or `fallback` if it is not a number.

### Exercise 3: validation
Write `static void setScore(int score)` that throws `IllegalArgumentException` unless the score is between 0 and 100.

### Exercise 4: order of output
What does this print?

```java
try {
    System.out.println("A");
    int x = 1 / 0;
    System.out.println("B");
} catch (ArithmeticException e) {
    System.out.println("C");
} finally {
    System.out.println("D");
}
System.out.println("E");
```

## Worked solutions

**Exercise 1.**

```java
static int safeDivide(int a, int b) {
    try {
        return a / b;
    } catch (ArithmeticException e) {
        return -1;
    }
}
```

`safeDivide(10, 2)` returns `5`; `safeDivide(10, 0)` returns `-1`.

**Exercise 2.**

```java
static int parseOrDefault(String s, int fallback) {
    try {
        return Integer.parseInt(s.trim());
    } catch (NumberFormatException e) {
        return fallback;
    }
}
```

`parseOrDefault(" 42 ", 0)` returns `42`; `parseOrDefault("x", 7)` returns `7`.

**Exercise 3.**

```java
static void setScore(int score) {
    if (score < 0 || score > 100) {
        throw new IllegalArgumentException("Score must be 0 to 100: " + score);
    }
    System.out.println("Score set to " + score);
}
```

`setScore(95)` prints `Score set to 95`; `setScore(120)` throws `IllegalArgumentException: Score must be 0 to 100: 120`.

**Exercise 4.** The output is:

```text
A
C
D
E
```

`B` is skipped because the exception happens first; `finally` (D) runs and the program continues (E).
