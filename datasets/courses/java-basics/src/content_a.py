"""Java Basics, modules 1 to 3. Text only; ``build_package.py`` turns it into the package."""


def L(title: str, minutes: int, body: str) -> dict:
    return {"title": title, "minutes": minutes, "body": body}


M1_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- explain what Java is and where it is used,
- describe the idea of "write once, run anywhere",
- name the main building blocks of a Java program.

## A language for many kinds of software

Java is a general-purpose, **object-oriented**, **statically typed** programming language first released by Sun Microsystems in 1995 and now maintained by Oracle and the open-source community (OpenJDK). Its design goals were simplicity, safety and portability. Today Java runs in:

| Area | Examples |
|------|----------|
| Enterprise back ends | banking systems, order processing, large web services |
| Android | many mobile apps are written in Java or Kotlin |
| Big data and tools | build tools, search engines, data pipelines |
| Education | a common first language for object-oriented programming |

## Write once, run anywhere

Most languages are compiled straight into machine code for one kind of computer. Java works differently. The Java compiler turns your source code into **bytecode**, a compact instruction set that does not belong to any real processor. A program called the **Java Virtual Machine (JVM)** then runs that bytecode. Because a JVM exists for Windows, macOS and Linux, the *same* compiled program runs on all of them without changes. This idea is called *write once, run anywhere*.

## Key words you will meet

- **Source code**: the text you write, saved in a file ending in `.java`.
- **Compiler (`javac`)**: checks your code and translates it to bytecode in a `.class` file.
- **Bytecode**: the portable, compiled form of your program.
- **JVM**: the program that loads and runs bytecode.
- **Class**: the basic unit of a Java program. All Java code lives inside classes.
- **Statically typed**: every variable has a type that is checked before the program runs, so many mistakes are caught early.

## Your first look at Java code

This is a complete Java program. You will learn every part of it in the next lessons.

```java
public class Welcome {
    public static void main(String[] args) {
        System.out.println("Welcome to Java!");
    }
}
```

Running it displays:

```text
Welcome to Java!
```

## Key points

- Java is compiled to bytecode and then run by the JVM, which makes programs portable.
- Every Java program is made of classes, and execution starts in a method called `main`.
- Types are checked before the program runs, which helps you find errors early.
'''

M1_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- explain the difference between the JDK, the JRE and the JVM,
- follow a program from source code to output,
- choose which part of Java you need on a computer.

## Three names, three jobs

People often mix up three terms. They are nested, like boxes inside boxes.

![The JDK contains the JRE, which contains the JVM and the class libraries](../../files/img/jvm-layers.png)

| Name | Stands for | What it is |
|------|------------|------------|
| **JVM** | Java Virtual Machine | The engine that loads and runs bytecode. |
| **JRE** | Java Runtime Environment | The JVM plus the standard class libraries (`String`, `List`, `Math` and thousands more). Enough to *run* Java programs. |
| **JDK** | Java Development Kit | The JRE plus developer tools such as `javac` (the compiler), `jar` and `javadoc`. You need it to *write and compile* programs. |

> To write Java you install the **JDK**. Modern distributions of Java include the runtime inside the JDK, so you rarely install the JRE on its own any more.

## From source to output

![A Java file is compiled to bytecode, which the JVM runs](../../files/img/compile-run.png)

1. You write `App.java` (source code).
2. `javac App.java` compiles it and creates `App.class` (bytecode). Compile errors stop here and nothing runs.
3. `java App` starts the JVM, which loads `App.class` and runs it.
4. The program prints its output.

Because step 2 produces bytecode and not machine code, the `.class` file is portable. Copy it to another computer with a JVM and it runs there too.

## Versions and long-term support

A new Java version appears every six months. Some are marked **LTS** (long-term support), for example Java 17 and Java 21. This course works with Java 17 or newer; **Java 21 is recommended**.

## A small experiment

Save this as `Sum.java`, compile and run it as shown in the next lesson:

```java
public class Sum {
    public static void main(String[] args) {
        int total = 2 + 3;
        System.out.println("2 + 3 = " + total);
    }
}
```

Expected output:

```text
2 + 3 = 5
```

## Key points

- JVM runs bytecode; JRE = JVM + libraries; JDK = JRE + developer tools.
- `javac` compiles `.java` to `.class`; `java` runs a class.
- Install a current LTS JDK to follow this course.
'''

M1_EX = r'''
## Exercises

Do these on paper or in a text file. No coding environment is needed yet.

### Exercise 1: match the terms
Match each description to JDK, JRE or JVM.

a. Contains the compiler `javac`.
b. Loads and runs bytecode.
c. The JVM together with the standard class libraries.

### Exercise 2: order the steps
Put these steps in the correct order: *run `java App`*, *write `App.java`*, *the program prints its output*, *run `javac App.java`*.

### Exercise 3: why portable?
In two or three sentences, explain why the same `.class` file can run on Windows and on Linux.

### Exercise 4: what do you need?
For each person, say whether they need the JDK or only a runtime: (a) a student writing programs, (b) a user who only runs a finished Java application.

## Worked solutions

**Exercise 1.** a = JDK, b = JVM, c = JRE.

**Exercise 2.** 1) write `App.java`, 2) run `javac App.java`, 3) run `java App`, 4) the program prints its output.

**Exercise 3.** The compiler produces bytecode, not machine code for one processor. Each operating system has its own JVM that understands the same bytecode, so the same `.class` file runs on all of them.

**Exercise 4.** (a) needs the JDK because it contains the compiler. (b) only needs a runtime (a JRE or any JDK).
'''

M1_QZ = r'''
## Knowledge check

Answer each question, then compare with the answer key.

1. What file extension does Java source code have?
2. What does `javac` produce?
3. Which of JDK, JRE and JVM contains the other two?
4. What does "write once, run anywhere" mean?
5. True or false: Java checks the types of variables before the program runs.
6. What is bytecode?
7. In which step would a spelling mistake in your code be reported: compiling or running?
8. Which Java versions does this course recommend?

## Answer key

1. `.java`
2. A `.class` file containing bytecode.
3. The JDK contains the JRE, which contains the JVM.
4. A compiled program runs unchanged on any system that has a JVM.
5. True. Java is statically typed.
6. The portable instruction set that the compiler produces and the JVM executes.
7. Compiling (`javac` reports syntax and type errors).
8. Java 17 or newer, with Java 21 recommended.
'''

M2_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- install a JDK and check that it works,
- write, compile and run your first Java program,
- read a compiler error message.

## Installing the JDK

1. Download a current **LTS JDK** (Java 21 is recommended) from a trusted distribution such as Eclipse Temurin (adoptium.net) or Oracle OpenJDK. Choose the installer for your operating system.
2. Run the installer and accept the defaults. On Windows, tick the option that sets `JAVA_HOME` and adds Java to the `PATH` if offered.
3. Open a **new** terminal window (Command Prompt, PowerShell, Terminal) and check both tools:

```text
java -version
javac -version
```

Each prints a version number, for example `openjdk version "21.0.2"` and `javac 21.0.2`. If the terminal says the command is not found, close it, reopen it and check that the JDK's `bin` folder is on your `PATH`.

## Choosing an editor

You can write Java in any text editor. Many beginners prefer a free editor or IDE with syntax colouring, for example Visual Studio Code with the Java extensions, IntelliJ IDEA Community Edition or Eclipse. This course only needs a text editor and a terminal, so every example works anywhere.

## Your first program

Create a folder, and inside it a file named exactly `Hello.java`:

```java
public class Hello {
    public static void main(String[] args) {
        System.out.println("Hello, Java!");
    }
}
```

Compile and run it from that folder:

```text
javac Hello.java
java Hello
```

The program prints:

```text
Hello, Java!
```

Since Java 11 you can also run a single file directly with `java Hello.java`, which compiles it in memory first.

## Anatomy of the program

| Part | Meaning |
|------|---------|
| `public class Hello` | Declares a class named `Hello`. A public class must live in a file with the same name: `Hello.java`. |
| `public static void main(String[] args)` | The entry point. The JVM starts running here. |
| `System.out.println(...)` | Prints text followed by a new line. |
| `{ }` | Braces group the body of a class or method. |
| `;` | Every statement ends with a semicolon. |

## Printing variations

```java
public class PrintDemo {
    public static void main(String[] args) {
        System.out.print("One ");
        System.out.print("Two");
        System.out.println();
        System.out.println("Three");
        System.out.printf("Pi is about %.2f%n", 3.14159);
    }
}
```

Output:

```text
One Two
Three
Pi is about 3.14
```

`print` does not add a new line, `println` does, and `printf` formats values (`%.2f` means two decimal places, `%n` is a new line).

## Comments

```java
// A single-line comment
/* A comment that
   spans several lines */
```

Comments are ignored by the compiler. Use them to explain *why*, not to repeat what the code obviously does.

## Reading compiler errors

Remove the semicolon after the string and compile again. The compiler reports something like:

```text
Hello.java:3: error: ';' expected
        System.out.println("Hello, Java!")
                                          ^
1 error
```

It names the file and line and points at the problem. Common beginner errors:

- **`class X is public, should be declared in a file named X.java`**: the file name must match the public class name.
- **`cannot find symbol`**: a name is misspelled, or Java is case sensitive (`system` is not `System`).
- **`';' expected`** or **`reached end of file while parsing`**: a missing semicolon or closing brace.

## Key points

- Install a JDK, then confirm with `java -version` and `javac -version`.
- `javac File.java` compiles; `java File` runs.
- A public class name must match its file name, and Java is case sensitive.
'''

M2_EX = r'''
## Exercises

Create each program in its own file and run it.

### Exercise 1: introduce yourself
Write a class `About` that prints three lines: your name, the course name and a sentence about why you are learning Java.

### Exercise 2: a banner
Write a class `Banner` that prints exactly this, using only `System.out.println`:

```text
*****************
*  JAVA BASICS  *
*****************
```

### Exercise 3: one line, two statements
Use `print` and `println` so that the words `Learning` and `Java` appear on one line, separated by a space, followed by a new line.

### Exercise 4: formatted output
Use `printf` to print `Total: 7.50` for the value `7.5` (two decimal places).

### Exercise 5: find the error
This program does not compile. Find and fix all the errors.

```java
public class Broken {
    public static void main(String[] args) {
        system.out.println("Hi")
    }
}
```

## Worked solutions

**Exercise 1.**

```java
public class About {
    public static void main(String[] args) {
        System.out.println("Ana Reddy");
        System.out.println("Java Basics");
        System.out.println("I want to build useful applications.");
    }
}
```

**Exercise 2.**

```java
public class Banner {
    public static void main(String[] args) {
        System.out.println("*****************");
        System.out.println("*  JAVA BASICS  *");
        System.out.println("*****************");
    }
}
```

**Exercise 3.**

```java
public class OneLine {
    public static void main(String[] args) {
        System.out.print("Learning ");
        System.out.println("Java");
    }
}
```

Output: `Learning Java`

**Exercise 4.**

```java
public class Total {
    public static void main(String[] args) {
        System.out.printf("Total: %.2f%n", 7.5);
    }
}
```

Output: `Total: 7.50`

**Exercise 5.** There are two errors: `system` must be `System` (capital S) and the statement is missing its semicolon.

```java
public class Broken {
    public static void main(String[] args) {
        System.out.println("Hi");
    }
}
```
'''

M2_QZ = r'''
## Knowledge check

1. Which command compiles `Hello.java`?
2. Which command runs the compiled class `Hello`?
3. Why must a public class named `Hello` be saved as `Hello.java`?
4. What is the difference between `print` and `println`?
5. What does `%n` do in a `printf` format string?
6. What is wrong with `system.out.println("x");`?
7. Which method does the JVM call first?
8. Give two kinds of problems the compiler reports.

## Answer key

1. `javac Hello.java`
2. `java Hello`
3. The compiler requires a public class to be in a file with the same name.
4. `println` adds a new line after the text; `print` does not.
5. It prints a platform-independent new line.
6. `system` must be `System`: Java is case sensitive.
7. `public static void main(String[] args)`.
8. For example a missing semicolon, a misspelled name (`cannot find symbol`), a type mismatch, or a missing closing brace.
'''

M3_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- declare variables and give them values,
- choose the right primitive type for a value,
- use `String`, constants and `var`,
- convert between types safely.

## What is a variable?

A variable is a named place in memory that holds a value. In Java you must say what **type** of value it holds.

```java
int age = 20;
double price = 19.99;
boolean active = true;
char grade = 'A';
String name = "Ana";
System.out.println(name + " is " + age + " years old.");
```

Output:

```text
Ana is 20 years old.
```

The pattern is `type name = value;`. You can also declare first and assign later: `int count; count = 5;`. Using a variable before it has a value is a compile error.

## The eight primitive types

| Type | Size | Holds | Example |
|------|------|-------|---------|
| `byte` | 8 bits | whole numbers -128 to 127 | `byte b = 100;` |
| `short` | 16 bits | whole numbers -32,768 to 32,767 | `short s = 1000;` |
| `int` | 32 bits | whole numbers about -2.1 billion to 2.1 billion | `int n = 42;` |
| `long` | 64 bits | very large whole numbers | `long big = 3_000_000_000L;` |
| `float` | 32 bits | decimal numbers (about 7 digits) | `float f = 1.5f;` |
| `double` | 64 bits | decimal numbers (about 15 digits) | `double d = 3.14;` |
| `char` | 16 bits | one character | `char c = 'J';` |
| `boolean` | | `true` or `false` | `boolean ok = true;` |

Use `int` for ordinary whole numbers and `double` for ordinary decimals. A `long` literal ends with `L`, a `float` literal with `f`. Underscores in numbers (`3_000_000_000L`) are allowed to make them readable.

## Strings

`String` is not a primitive but a class you use all the time. Text goes in double quotes, a single `char` in single quotes. Joining strings with `+` is called concatenation.

```java
String first = "Java";
String second = "Basics";
String title = first + " " + second;
System.out.println(title);
System.out.println(title.length());
```

Output:

```text
Java Basics
11
```

## Naming rules and style

- Names may contain letters, digits, `_` and `$`, and cannot start with a digit.
- Names are case sensitive: `count` and `Count` are different.
- Reserved words such as `class`, `int` and `if` cannot be used.
- Style: variables and methods use `camelCase` (`totalPrice`), classes use `PascalCase` (`StudentRecord`), constants use `UPPER_SNAKE_CASE`.

## Constants and `var`

```java
final double TAX_RATE = 0.18;     // cannot be changed after assignment
var message = "Hello";            // the compiler infers String
var count = 10;                   // inferred as int
```

`var` only works for local variables that are given a value on the same line. The variable still has one fixed type.

## Converting between types

Java converts automatically when no information can be lost (a *widening* conversion). Going the other way needs an explicit **cast**.

```java
int whole = 7;
double wide = whole;          // widening: 7.0
double pi = 9.7;
int narrow = (int) pi;        // narrowing: decimals are cut off, not rounded
System.out.println(wide);
System.out.println(narrow);
```

Output:

```text
7.0
9
```

## Integer division and overflow

Dividing two `int` values gives an `int`: the remainder is discarded. And an `int` that goes past its maximum wraps around.

```java
System.out.println(7 / 2);
System.out.println(7 / 2.0);
System.out.println(7 % 2);
int max = Integer.MAX_VALUE;
System.out.println(max + 1);
```

Output:

```text
3
3.5
1
-2147483648
```

Use `long` when a number may exceed about 2.1 billion.

## Characters are numbers too

```java
char letter = 'A';
System.out.println(letter + 1);
System.out.println((char) (letter + 1));
```

Output:

```text
66
B
```

`'A'` is stored as the number 65, so `letter + 1` is the `int` 66. The cast `(char)` turns it back into a character.

## Key points

- Declare variables as `type name = value;` and pick `int`, `double`, `boolean`, `char` or `String` for most work.
- `final` makes a constant; `var` lets the compiler infer a local type.
- Casting to a smaller type truncates; integer division drops the remainder; `int` overflow wraps around.
'''

M3_EX = r'''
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
'''

M3_QZ = r'''
## Knowledge check

1. Which type would you use for a person's age?
2. Which type would you use for a price such as 19.99?
3. What is the value of `7 / 2` in Java?
4. What does the keyword `final` do to a variable?
5. What is the difference between `'A'` and `"A"`?
6. What happens when you add 1 to `Integer.MAX_VALUE`?
7. What does `(int) 9.7` give?
8. Which of these is a valid variable name: `2fast`, `total_price`, `class`?
9. What does `var x = 5;` infer for the type of `x`?

## Answer key

1. `int` (or `byte`/`short` if you want to save space, but `int` is the normal choice).
2. `double`.
3. `3`, because integer division drops the remainder.
4. It makes the variable a constant: it cannot be assigned a second time.
5. `'A'` is a single `char`; `"A"` is a `String` with one character.
6. It overflows and wraps around to `-2147483648`.
7. `9` (the decimals are cut off).
8. `total_price`. `2fast` starts with a digit and `class` is a reserved word.
9. `int`.
'''

M3_L2 = r'''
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
'''

MODULES = [
    {
        "n": 1,
        "title": "Introduction to Java and the JDK, JRE and JVM",
        "description": "What Java is, where it is used, and how the JDK, JRE and JVM fit together from source code to a running program.",
        "learn": [L("What is Java?", 15, M1_L1), L("JDK, JRE and JVM: how a Java program runs", 20, M1_L2)],
        "practice": L("Hands-on exercises: Java and its tools", 15, M1_EX),
        "check": L("Knowledge check: Introduction to Java", 10, M1_QZ),
    },
    {
        "n": 2,
        "title": "Installing Java and writing the first program",
        "description": "Install a JDK, compile and run Hello World, understand each part of the program and learn to read compiler errors.",
        "learn": [L("Installing the JDK and running your first program", 30, M2_L1)],
        "practice": L("Hands-on exercises: first programs", 25, M2_EX),
        "check": L("Knowledge check: first program", 10, M2_QZ),
    },
    {
        "n": 3,
        "title": "Variables and data types",
        "description": "Declare variables, choose among the primitive types, use strings, constants and var, convert types safely and read keyboard input.",
        "learn": [L("Variables, primitive types and Strings", 35, M3_L1), L("Reading input with Scanner", 20, M3_L2)],
        "practice": L("Hands-on exercises: variables and types", 30, M3_EX),
        "check": L("Knowledge check: variables and data types", 10, M3_QZ),
    },
]
