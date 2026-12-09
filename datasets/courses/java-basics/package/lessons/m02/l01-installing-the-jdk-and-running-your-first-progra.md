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
