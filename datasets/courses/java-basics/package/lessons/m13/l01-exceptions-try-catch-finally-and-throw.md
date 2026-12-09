## Learning objectives

By the end of this lesson you will be able to:

- explain what an exception is and read a stack trace,
- handle errors with `try`, `catch` and `finally`,
- distinguish checked and unchecked exceptions,
- throw exceptions and write a custom exception class.

## What is an exception?

An **exception** is an object that represents a problem found while the program runs: dividing by zero, a missing file, a bad number. If nothing handles it, the program stops and prints a **stack trace**.

```java
public class Crash {
    public static void main(String[] args) {
        int[] data = {1, 2, 3};
        System.out.println(data[5]);
    }
}
```

Output (shortened):

```text
Exception in thread "main" java.lang.ArrayIndexOutOfBoundsException: Index 5 out of bounds for length 3
    at Crash.main(Crash.java:4)
```

Read a stack trace from the top: the first line names the exception and message; the next lines show where it happened, with the file and line number.

## try and catch

![Control flow of try, catch and finally](../../files/img/exception-flow.png)

Put risky code in a `try` block and the recovery in `catch`.

```java
public class SafeParse {
    public static void main(String[] args) {
        String text = "abc";
        try {
            int n = Integer.parseInt(text);
            System.out.println("Number: " + n);
        } catch (NumberFormatException e) {
            System.out.println("Not a number: " + text);
        }
        System.out.println("Program continues");
    }
}
```

Output:

```text
Not a number: abc
Program continues
```

When `parseInt` throws, Java jumps straight to the matching `catch`, skipping the rest of the `try` block. The program then carries on.

## Several catch blocks and `finally`

```java
try {
    int result = 10 / divisor;
    System.out.println(result);
} catch (ArithmeticException e) {
    System.out.println("Cannot divide by zero");
} catch (Exception e) {
    System.out.println("Something else went wrong: " + e.getMessage());
} finally {
    System.out.println("Done");
}
```

With `divisor = 0` the output is:

```text
Cannot divide by zero
Done
```

With `divisor = 5` it is:

```text
2
Done
```

The `finally` block **always** runs, whether or not an exception occurred. Use it for clean-up. Order catch blocks from the most specific to the most general; a general `Exception` first would hide the others.

## Try-with-resources

Objects that must be closed (files, scanners) implement `AutoCloseable`. Declare them in the `try (...)` header and Java closes them for you, even if an exception occurs.

```java
try (Scanner in = new Scanner("5 6")) {
    System.out.println(in.nextInt() + in.nextInt());
}
```

Output: `11`

## Checked and unchecked exceptions

- **Unchecked** (`RuntimeException` and its subclasses, such as `NullPointerException`, `IllegalArgumentException`) usually signal programming mistakes. You are not forced to catch them.
- **Checked** (such as `IOException`) signal problems outside the program's control. The compiler **requires** you to catch them or declare them with `throws`.

## Throwing exceptions

Use `throw` to signal a problem in your own code, and `throws` to declare that a method may pass one on.

```java
public class Age {
    static void check(int age) {
        if (age < 0) {
            throw new IllegalArgumentException("Age cannot be negative: " + age);
        }
        System.out.println("Valid age " + age);
    }

    public static void main(String[] args) {
        check(20);
        try {
            check(-3);
        } catch (IllegalArgumentException e) {
            System.out.println("Error: " + e.getMessage());
        }
    }
}
```

Output:

```text
Valid age 20
Error: Age cannot be negative: -3
```

## Custom exceptions

Create your own exception by extending `Exception` (checked) or `RuntimeException` (unchecked).

```java
public class InsufficientFundsException extends Exception {
    public InsufficientFundsException(String message) {
        super(message);
    }
}

public class Wallet {
    private int balance = 50;

    public void spend(int amount) throws InsufficientFundsException {
        if (amount > balance) {
            throw new InsufficientFundsException("Need " + (amount - balance) + " more");
        }
        balance -= amount;
    }
}
```

```java
Wallet w = new Wallet();
try {
    w.spend(80);
} catch (InsufficientFundsException e) {
    System.out.println(e.getMessage());
}
```

Output: `Need 30 more`

## Good practice

- Catch the **most specific** exception you can handle; never leave an empty `catch`.
- Do not use exceptions for normal control flow.
- Give messages that say what went wrong and which value caused it.
- Do not catch an exception unless you can do something useful with it; otherwise let it travel up.

## Key points

- `try` runs risky code, `catch` handles it, `finally` always runs.
- Checked exceptions must be caught or declared; unchecked need not be.
- `throw` raises an exception; `throws` declares one.
