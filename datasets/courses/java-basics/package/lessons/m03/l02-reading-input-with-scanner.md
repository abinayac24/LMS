## Learning objectives

By the end of this lesson you will be able to:

- read input from the keyboard with `Scanner`,
- combine input, variables and output in a small program,
- avoid the most common input mistakes.

## Reading input with `Scanner`

Programs become useful when they react to what a user types. The `Scanner` class from `java.util` reads text from the keyboard.

```java
import java.util.Scanner;

public class Greeting {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        System.out.print("Your name: ");
        String name = in.nextLine();
        System.out.print("Your age: ");
        int age = in.nextInt();
        System.out.println("Hello " + name + ", next year you will be " + (age + 1) + ".");
        in.close();
    }
}
```

If the user types `Meera` and `24`, the program prints:

```text
Your name: Your age: Hello Meera, next year you will be 25.
```

(The prompts appear without new lines because `print` is used, and typing happens in the terminal.)

| Method | Reads |
|--------|-------|
| `nextLine()` | a whole line as a `String` |
| `next()` | one word |
| `nextInt()` | an `int` |
| `nextDouble()` | a `double` |
| `nextBoolean()` | `true` or `false` |

## A classic trap

If you call `nextInt()` and then `nextLine()`, the `nextLine()` returns an *empty* string. `nextInt()` reads the number but leaves the Enter key (the new line) waiting in the input. The fix is to call `in.nextLine();` once to consume it before reading the next line.

```java
int age = in.nextInt();
in.nextLine();                 // consume the leftover new line
String city = in.nextLine();
```

## Invalid input

If the user types `abc` where a number is expected, `nextInt()` throws an `InputMismatchException` and the program stops. You will learn to handle that cleanly in the exception-handling module. For now, check with `hasNextInt()` before reading when robustness matters.

## A complete example: a simple calculator

```java
import java.util.Scanner;

public class AddTwo {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        System.out.print("First number: ");
        double a = in.nextDouble();
        System.out.print("Second number: ");
        double b = in.nextDouble();
        System.out.println("Sum = " + (a + b));
    }
}
```

With inputs `2.5` and `4`, the last line printed is:

```text
Sum = 6.5
```

## Key points

- `Scanner` reads typed input; use `nextLine()` for text and `nextInt()` or `nextDouble()` for numbers.
- After `nextInt()` consume the left-over new line before calling `nextLine()`.
- Wrap arithmetic in parentheses when mixing it with string concatenation: `"x" + (1 + 2)` prints `x3`.
