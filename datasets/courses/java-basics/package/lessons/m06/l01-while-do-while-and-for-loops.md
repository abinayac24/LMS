## Learning objectives

By the end of this lesson you will be able to:

- repeat work with `while`, `do-while` and `for` loops,
- control loops with `break` and `continue`,
- build nested loops and classic loop patterns.

## The `while` loop

A `while` loop repeats as long as its condition is true. The condition is checked *before* each pass.

```java
int count = 1;
while (count <= 3) {
    System.out.println("Round " + count);
    count++;
}
```

Output:

```text
Round 1
Round 2
Round 3
```

If nothing in the loop ever makes the condition false, the loop never ends (an *infinite loop*). Always make sure the loop variable changes.

## The `do-while` loop

A `do-while` loop checks its condition *after* the body, so the body always runs at least once.

```java
int n = 10;
do {
    System.out.println("n is " + n);
    n++;
} while (n < 5);
```

Output: `n is 10`

## The `for` loop

A `for` loop puts the start, the condition and the step on one line. It is the usual choice when you know how many times to repeat.

```java
for (int i = 1; i <= 5; i++) {
    System.out.println(i * i);
}
```

Output:

```text
1
4
9
16
25
```

A running total:

```java
int sum = 0;
for (int i = 1; i <= 5; i++) {
    sum += i;
}
System.out.println("Sum = " + sum);
```

Output: `Sum = 15`

## `break` and `continue`

`break` leaves the loop immediately. `continue` skips the rest of the current pass and moves to the next.

```java
for (int i = 1; i <= 10; i++) {
    if (i % 2 == 0) {
        continue;       // skip even numbers
    }
    if (i > 7) {
        break;          // stop after 7
    }
    System.out.println(i);
}
```

Output:

```text
1
3
5
7
```

## Nested loops

A loop inside a loop runs the inner loop completely for every pass of the outer one.

```java
for (int row = 1; row <= 3; row++) {
    for (int col = 1; col <= row; col++) {
        System.out.print("*");
    }
    System.out.println();
}
```

Output:

```text
*
**
***
```

## A worked pattern: factorial

```java
int number = 5;
long factorial = 1;
for (int i = 2; i <= number; i++) {
    factorial *= i;
}
System.out.println(number + "! = " + factorial);
```

Output: `5! = 120`

## Key points

- Use `for` when the count is known, `while` when it depends on a condition, `do-while` when the body must run at least once.
- `break` exits a loop; `continue` skips to the next pass.
- Make sure every loop has a way to end.
