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
