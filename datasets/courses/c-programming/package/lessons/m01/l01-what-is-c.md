## Learning objectives

By the end of this lesson you will be able to:

- explain what C is and who created it,
- name the kinds of software that are written in C,
- describe the main characteristics of the language,
- recognise the parts of a very small C program.

## A language close to the machine

C was designed by Dennis Ritchie at Bell Labs in the early 1970s so that the Unix operating system could be written in a language other than assembly. Half a century later it is still one of the most widely used languages, because it gives the programmer direct, predictable control over memory and the processor while remaining portable between very different computers.

| Area | Examples of software written largely in C |
|------|-------------------------------------------|
| Operating systems | the Linux kernel, parts of Windows and macOS, BSD systems |
| Embedded systems | firmware in cars, routers, medical devices and microcontrollers |
| Databases and tools | SQLite, Git, many compilers and interpreters |
| Language runtimes | the reference implementations of Python and Ruby |
| Performance-critical code | graphics drivers, game engine cores, networking stacks |

## Characteristics of C

- **Compiled.** A compiler translates your source code into machine code before the program runs. There is no virtual machine between your program and the processor.
- **Procedural.** A program is organised as functions that operate on data. There are no classes.
- **Statically typed.** Every variable has a type that is fixed at compile time.
- **Manual memory management.** You decide how long data lives. This is powerful and is also the source of C's most serious mistakes, which later modules cover in detail.
- **Small.** The language itself has few keywords. Most of the work is done by the standard library.

## Your first look at C

This is a complete program. Each part is explained in module 3.

```c
#include <stdio.h>

int main(void) {
    printf("Hello, C!\n");
    return 0;
}
```

Running it prints:

```text
Hello, C!
```

- `#include <stdio.h>` makes the standard input and output functions, such as `printf`, available.
- `int main(void)` is the function where every C program starts.
- `printf` writes text to the screen, and `\n` ends the line.
- `return 0;` tells the operating system that the program finished successfully.

## Common mistakes

- **Treating C and C++ as the same language.** C++ grew out of C but is a different language with classes, templates and its own library. This course teaches C only.
- **Forgetting the semicolon.** Most C statements end with `;`. A missing one is usually reported on the line *after* the real mistake.
- **Expecting the language to protect you.** C trusts the programmer. It will let you read past the end of an array and will not warn you at run time. Later lessons show how to write code that does not do this.

## Key points

- C is a compiled, procedural, statically typed language created in the early 1970s.
- It is used wherever speed, small size or direct hardware access matter.
- Every C program starts in `main`.
