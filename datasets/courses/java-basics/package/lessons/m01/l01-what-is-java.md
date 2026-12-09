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
