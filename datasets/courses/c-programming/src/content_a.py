"""C Programming, modules 1 to 5. Text only; ``build_package.py`` turns it into the package.

Fenced ``c`` blocks that contain ``int main`` are complete programs and are collected into the
per-module code-example files. Other ``c`` blocks are fragments and are not collected.
"""


def L(title: str, minutes: int, body: str) -> dict:
    return {"title": title, "minutes": minutes, "body": body}


M1_L1 = r'''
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
'''

M1_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- name the main versions of the C standard and say which one this course uses,
- list the strengths of C and the risks that come with them,
- explain in plain words what *undefined behaviour* means.

## The C standards

C is defined by an international standard so that a program written for one compiler works with another.

| Name | Year | What it added |
|------|------|---------------|
| C89 / C90 (ANSI C) | 1989 / 1990 | the first standard |
| C99 | 1999 | `//` comments, declarations anywhere in a block, `stdint.h`, `bool` through `stdbool.h` |
| C11 | 2011 | threads, `_Static_assert`, safer library additions |
| C17 | 2018 | defect fixes only, no new features |
| C23 | 2024 | `true`, `false` and `nullptr` as keywords and other additions |

This course targets **C17**, which is what the compiler option `-std=c17` selects. Everything taught also works under C11, and nothing taught requires a compiler extension.

## Strengths and risks

| Strength | The risk that comes with it |
|----------|-----------------------------|
| Direct access to memory through pointers | reading or writing the wrong memory |
| No hidden runtime costs | no automatic bounds checking on arrays |
| Programs are small and fast | you must free memory you allocate |
| Runs on almost every processor | integer sizes and some behaviour differ between systems |

## Undefined behaviour

When a program breaks a rule that the standard says the compiler does not have to check, the result is called **undefined behaviour**. The program may crash, print nonsense, appear to work, or work today and fail after a compiler upgrade. Examples you will meet in this course are using an uninitialised variable, reading past the end of an array and using memory after it has been freed.

The following program shows a *safe* way to find out a limit of your system instead of guessing it:

```c
#include <limits.h>
#include <stdio.h>

int main(void) {
    printf("Largest int: %d\n", INT_MAX);
    printf("Smallest int: %d\n", INT_MIN);
    return 0;
}
```

On a system where `int` has 32 bits, which is almost every computer you will use, the output is:

```text
Largest int: 2147483647
Smallest int: -2147483648
```

The header `limits.h` is part of the standard. Using its names makes your program correct on systems where the numbers are different.

## Common mistakes

- **Assuming a type has the same size everywhere.** Use `limits.h` and `sizeof` instead of fixed numbers.
- **Relying on code that "worked once".** With undefined behaviour, one successful run proves nothing.
- **Compiling without warnings.** Many of the mistakes above are reported by the compiler if you ask it to. Module 3 shows how.

## Key points

- This course uses the C17 standard and the standard library only.
- C's power and its risks come from the same place: it does what you write.
- Undefined behaviour means the standard gives no guarantee at all, so avoid it rather than test for it.
'''

M1_EX = r'''
## Exercises

### Exercise 1: introduce yourself
Write a program that prints your name on the first line and `C Programming` on the second line.

### Exercise 2: a message box
Print the following three lines exactly:

```text
+-----------+
| Learning C |
+-----------+
```

Then fix the frame so that the right edges line up.

### Exercise 3: predict the output
What does this program print?

```c
#include <stdio.h>

int main(void) {
    printf("One\tTwo\n");
    printf("Three\n\n");
    printf("Four");
    return 0;
}
```

### Exercise 4: find the mistakes
This program has three mistakes. Find them without compiling it first.

```c
#include <stdio.h>

int main(void) {
    printf("Hello")
    printf("World\n");
    retrun 0;
}
```

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int main(void) {
    printf("Asha Verma\n");
    printf("C Programming\n");
    return 0;
}
```

**Exercise 2.** The text line is one character wider than the borders. Make the borders one character longer (or remove a space):

```c
#include <stdio.h>

int main(void) {
    printf("+------------+\n");
    printf("| Learning C |\n");
    printf("+------------+\n");
    return 0;
}
```

**Exercise 3.** `\t` is a tab, so the first line is `One`, a tab, then `Two`. `Three` is followed by a blank line because of the two `\n`. The last `printf` has no `\n`, so the output ends without a new line:

```text
One	Two
Three

Four
```

**Exercise 4.** (1) The first `printf` is missing its semicolon. (2) `retrun` is a misspelling of `return`. (3) The two `printf` calls would print `HelloWorld` on one line because the first has no `\n`; this is a logic slip rather than an error, and you should decide whether it is what you want.
'''

M1_QZ = r'''
## Questions

1. Who created C, and what was it first used to write?
2. Name three kinds of software that are commonly written in C.
3. What does it mean that C is a *compiled* language?
4. Which version of the C standard does this course use?
5. In one sentence, what is undefined behaviour?
6. Why should you use `INT_MAX` from `limits.h` instead of typing `2147483647`?

## Answers

1. Dennis Ritchie, at Bell Labs in the early 1970s, to write the Unix operating system.
2. Any three of: operating system kernels, embedded firmware, databases, language runtimes, drivers, compilers.
3. A compiler translates the whole source file to machine code before the program runs, so the program runs directly on the processor.
4. C17 (selected with `-std=c17`); C11 also works.
5. Behaviour the standard does not define, so the program may crash, print nonsense or appear to work.
6. `INT_MAX` is correct on every system, including those where `int` is not 32 bits, and it says what the number means.
'''

M2_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- install a C compiler on Windows, macOS or Linux,
- check that the compiler works from the command line,
- choose a text editor for writing C,
- compile and run a first program and read a simple compiler error.

## What you need

Two things: a **compiler** that turns `.c` files into a program, and a **text editor** to write the files. The most widely used free compiler is **GCC** (the GNU Compiler Collection). **Clang** is a compatible alternative and the default on macOS. Everything in this course works with either.

## Install the compiler

| System | Typical way to install | Check |
|--------|------------------------|-------|
| Linux (Debian or Ubuntu) | `sudo apt install build-essential gdb` | `gcc --version` |
| Linux (Fedora) | `sudo dnf install gcc gdb make` | `gcc --version` |
| macOS | run `xcode-select --install` in a terminal | `clang --version` |
| Windows | install **MSYS2** from msys2.org, then in its terminal run `pacman -S mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-gdb` and add the `ucrt64\bin` folder to your `PATH` | `gcc --version` |

Windows users can alternatively use the **Windows Subsystem for Linux (WSL)** and follow the Ubuntu instructions. On macOS the command `gcc` is usually Clang under another name; this is fine.

Open a new terminal after installing and run the check command. It should print a version number. If it says the command is not found, the folder holding the compiler is not on your `PATH`.

## Choose an editor

Any plain-text editor works. **Visual Studio Code** with the Microsoft C/C++ extension is a popular choice because it highlights syntax and can run the debugger. Avoid word processors: they insert characters the compiler cannot read.

## Your first compile

Create a folder for the course, for example `c-course`, and a file `hello.c` inside it:

```c
#include <stdio.h>

int main(void) {
    printf("It works!\n");
    return 0;
}
```

In a terminal opened in that folder, compile and run it:

```text
gcc -std=c17 -Wall -Wextra -o hello hello.c
./hello
```

On Windows, run the program with `hello.exe` (or `.\hello.exe` in PowerShell). The output is:

```text
It works!
```

The options are:

| Option | Meaning |
|--------|---------|
| `-std=c17` | use the C17 standard |
| `-Wall -Wextra` | turn on the most useful warnings |
| `-o hello` | name the program `hello` |

## Reading a compiler message

If you delete the semicolon after the `printf` call and compile again, GCC reports something like:

```text
hello.c: In function 'main':
hello.c:5:29: error: expected ';' before 'return'
```

The message gives the **file**, the **line** and **column**, the kind (`error` or `warning`) and a description. The real mistake may be on the line before the one reported, as here. Always fix the first error first: later errors are often caused by it.

## Common mistakes

- **Editing the file but running the old program.** Compile again after every change.
- **Saving the file as `hello.c.txt`.** Some systems hide extensions. Check that the name really ends in `.c`.
- **Ignoring warnings.** A warning is the compiler telling you the code is probably wrong. This course always compiles with `-Wall -Wextra` and expects no warnings.

## Key points

- You need a compiler (GCC or Clang) and a plain-text editor.
- `gcc -std=c17 -Wall -Wextra -o name name.c` compiles; `./name` runs.
- Read errors from the first one down, and treat warnings as mistakes to fix.
'''

M2_EX = r'''
## Exercises

### Exercise 1: check your tools
Run the version command for your compiler and write down the version number it reports.

### Exercise 2: compile and run
Create `welcome.c` that prints `Welcome to C-101`. Compile it with `-std=c17 -Wall -Wextra` and run it.

### Exercise 3: provoke and read an error
Remove the closing quote from the string in your program and compile. Write down the file, line and message. Put the quote back and compile again.

### Exercise 4: a warning
Compile this program. What does the compiler say, and why?

```c
#include <stdio.h>

int main(void) {
    int unused = 5;
    printf("Done\n");
    return 0;
}
```

## Worked solutions

**Exercise 1.** For example `gcc (Ubuntu 13.2.0-23ubuntu4) 13.2.0`. Any version from GCC 9 upwards or a recent Clang supports C17.

**Exercise 2.**

```c
#include <stdio.h>

int main(void) {
    printf("Welcome to C-101\n");
    return 0;
}
```

```text
gcc -std=c17 -Wall -Wextra -o welcome welcome.c
./welcome
```

**Exercise 3.** The compiler reports a missing terminating quote, with the line number of the `printf`. A missing quote typically produces more than one message; fix the first and recompile.

**Exercise 4.** With `-Wall` GCC reports `warning: unused variable 'unused'`. The variable is declared and never used, which is usually a sign of a leftover or a mistake. The program still runs and prints `Done`.
'''

M2_QZ = r'''
## Questions

1. What are the two tools you need to write C programs?
2. Name two compilers that can compile this course's examples.
3. What does the option `-o hello` do?
4. Why should you use `-Wall -Wextra` every time?
5. An error is reported on line 8, but line 8 looks correct. Where should you look?
6. You changed `hello.c`, but running `./hello` shows the old output. What did you forget?

## Answers

1. A compiler and a plain-text editor (or an editor with C support).
2. GCC and Clang.
3. It names the output program `hello` instead of the default.
4. They enable warnings that catch many likely mistakes before the program runs.
5. On the line before it, for example a missing semicolon.
6. To compile again after the change.
'''

M3_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- name and explain every part of a minimal C program,
- write comments,
- use the `main` function and its return value,
- explain what a statement and a block are.

## The shape of a program

```c
#include <stdio.h>   /* 1: preprocessor directive */

// 2: a function definition
int main(void) {
    printf("Program structure\n");   // 3: a statement
    return 0;                        // 4: a return statement
}
```

Output:

```text
Program structure
```

1. **`#include <stdio.h>`** is handled before compilation. It copies the declarations of the standard input and output functions into your file. Without it the compiler does not know what `printf` is.
2. **`int main(void)`** defines the function that runs first. `int` is the type of the value it returns. `void` between the brackets means it takes no arguments.
3. A **statement** is one instruction and ends with a semicolon.
4. **`return 0;`** ends `main`. The value goes to the operating system as the *exit status*: `0` means success, anything else means failure. The constants `EXIT_SUCCESS` and `EXIT_FAILURE` in `stdlib.h` say the same thing more clearly.

Statements between `{` and `}` form a **block**. Functions, loops and conditions all use blocks.

## Comments

Comments are ignored by the compiler and exist for people.

```c
#include <stdio.h>

int main(void) {
    // A line comment runs to the end of the line.
    /* A block comment
       can span several lines. */
    printf("Comments are not printed\n");
    return 0;
}
```

```text
Comments are not printed
```

Write comments that explain **why** the code does something, not what a line already says. `i = i + 1; // add one to i` adds nothing.

## Layout and style

C ignores extra spaces and new lines, so the compiler accepts `int main(void){printf("x");return 0;}`. People cannot read that. Follow these habits from the start:

- one statement per line,
- four spaces of indentation inside every block,
- a blank line between logical groups,
- meaningful names such as `total_marks`, not `tm`.

## Exit status

You can see the exit status in a terminal. After running a program, `echo $?` prints it on Linux and macOS (`echo %ERRORLEVEL%` in Windows Command Prompt).

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    printf("Reporting failure on purpose\n");
    return EXIT_FAILURE;
}
```

```text
Reporting failure on purpose
```

Afterwards `echo $?` prints `1` on most systems.

## Common mistakes

- **Writing `void main()`.** The standard form returns `int`. Use `int main(void)`.
- **Nested block comments.** `/* ... /* ... */ ... */` ends at the first `*/`, and the rest is an error.
- **Forgetting that `main` must be unique.** A program has exactly one `main`.
- **Missing braces.** Every `{` needs its `}`. An editor that highlights matching braces helps.

## Key points

- `#include` brings in declarations, `main` is where the program starts, and statements end with `;`.
- `return 0` from `main` means success.
- Comments explain intent; readable layout matters as much as correctness.
'''

M3_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- describe the four stages that turn source code into a program,
- run each stage separately with GCC,
- explain the difference between a compile error and a linker error,
- use the standard warning and debugging options.

## From source to program

![The stages from a C source file to a running program](../../files/img/compile-pipeline.png)

Compiling is really four steps, and `gcc` runs them all for you:

| Stage | Input | Output | What happens |
|-------|-------|--------|--------------|
| Preprocessing | `hello.c` | expanded source | `#include` and `#define` are processed, comments removed |
| Compilation | expanded source | assembly | the C code is translated and checked for errors |
| Assembly | assembly | `hello.o` (object file) | assembly becomes machine code |
| Linking | object files and libraries | `hello` | pieces are joined, and library code such as `printf` is added |

## Running the stages yourself

Use this program:

```c
#include <stdio.h>

int main(void) {
    printf("Stages\n");
    return 0;
}
```

```text
gcc -E hello.c -o hello.i      # preprocess only
gcc -S hello.c -o hello.s      # compile to assembly
gcc -c hello.c -o hello.o      # compile and assemble to an object file
gcc hello.o -o hello           # link
./hello
```

The last command prints:

```text
Stages
```

Open `hello.i` in your editor. It is several hundred lines long because the contents of `stdio.h` were pasted in, and your own code is at the very end.

## Compile errors and linker errors

A **compile error** means the compiler could not understand your code, for example a missing semicolon or an undeclared name. A **linker error** means every file compiled but a function that is used was never found, for example because it was misspelled in one place and defined in another:

```text
undefined reference to 'prnitf'
```

The message names the missing function. The fix is in the code or in the list of files you pass to the compiler, not in the syntax.

## Options you will use throughout

| Option | Purpose |
|--------|---------|
| `-std=c17` | select the language version |
| `-Wall -Wextra` | enable common warnings |
| `-Wpedantic` | warn about code outside the standard |
| `-g` | include debugging information for `gdb` |
| `-O0` | no optimisation, easiest to debug (the default) |
| `-O2` | optimise for speed |

A good default command for this course is:

```text
gcc -std=c17 -Wall -Wextra -Wpedantic -g -o program program.c
```

## Common mistakes

- **Mixing up `-c` and `-o`.** `-c` stops before linking; `-o` names the output.
- **Running a program that failed to compile.** If an old executable exists, it will run instead and confuse you.
- **Treating linker errors as syntax errors.** Look for a missing definition or a file missing from the command.

## Key points

- Source code is preprocessed, compiled, assembled and linked.
- Compile errors are about syntax and declarations; linker errors are about missing definitions.
- Compile with `-std=c17 -Wall -Wextra -g` while learning.
'''

M3_EX = r'''
## Exercises

### Exercise 1: add a comment
Add a block comment at the top of a program that states its purpose and your name, and a line comment before the `printf`. Check that the output does not change.

### Exercise 2: exit status
Write a program that prints `Finished` and returns `EXIT_SUCCESS`. Run it and display the exit status in your terminal.

### Exercise 3: the stages
Run the four commands from the lesson on your `hello.c`. How many lines does `hello.i` have? Is `hello.o` readable as text?

### Exercise 4: link error
Rename the call `printf` to `printff` in a copy of the program and compile. What is reported? Is it a compile error or a linker error?

## Worked solutions

**Exercise 1.**

```c
/* greeting.c - prints a greeting. Written by Asha. */
#include <stdio.h>

int main(void) {
    // Print the greeting.
    printf("Hello\n");
    return 0;
}
```

```text
Hello
```

**Exercise 2.**

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    printf("Finished\n");
    return EXIT_SUCCESS;
}
```

After `./program`, `echo $?` prints `0`.

**Exercise 3.** `hello.i` has several hundred lines on a typical system, and the exact count depends on the compiler version. `hello.o` is binary machine code, so a text editor shows unreadable characters; use `objdump -d hello.o` if you want to see it as assembly.

**Exercise 4.** GCC reports an implicit declaration of `printff` as a warning or error, depending on the version and standard (in C99 and later this is not allowed). It is a **compile** problem: the compiler has no declaration for the name. If the compiler accepted it, the linker would then report `undefined reference to printff`.
'''

M3_QZ = r'''
## Questions

1. What does the preprocessor do with `#include <stdio.h>`?
2. What is the exit status of a program that ends with `return 0;`?
3. List the four stages from source to executable in order.
4. What is the difference between a compile error and a linker error?
5. Which option adds information that `gdb` needs?
6. Why is `void main()` not recommended?

## Answers

1. It copies the contents of the header into the source before compilation.
2. 0, meaning success.
3. Preprocessing, compilation, assembly, linking.
4. A compile error means the compiler could not accept the code; a linker error means a function or variable that is used has no definition.
5. `-g`.
6. The standard form of `main` returns `int`, and a different form is not portable.
'''

M4_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- declare and initialise variables,
- choose good variable names,
- explain what a variable is in memory,
- avoid reading a variable that has no value.

## A variable is a named piece of memory

A **variable** is a named location in memory that holds a value of one type. You must **declare** it before you use it. The declaration states the type and the name:

```c
#include <stdio.h>

int main(void) {
    int age = 19;            // declare and initialise
    double height = 1.72;    // a number with decimals
    char grade = 'A';        // one character, in single quotes

    printf("Age: %d\n", age);
    printf("Height: %.2f\n", height);
    printf("Grade: %c\n", grade);
    return 0;
}
```

```text
Age: 19
Height: 1.72
Grade: A
```

`%d`, `%.2f` and `%c` are *format specifiers*. They are explained fully in module 6. For now: `%d` prints an `int`, `%f` a `double`, `%c` a `char`.

## Declaration, definition and initialisation

- **Declaration**: tells the compiler the name and type.
- **Definition**: reserves the memory. For a local variable, the declaration is also the definition.
- **Initialisation**: gives the variable its first value. Do it on the same line.

You can declare several variables of one type on a line, but one per line is clearer:

```c
int width = 4;
int height = 5;
int area = width * height;   // 20
```

## Assignment

After declaring, change the value with `=`:

```c
#include <stdio.h>

int main(void) {
    int score = 10;
    score = 25;
    score = score + 5;
    printf("%d\n", score);
    return 0;
}
```

```text
30
```

Here `=` means "store the value on the right in the variable on the left". It is not the mathematical equals sign; comparison uses `==` (module 5).

## Naming rules and style

- Names may contain letters, digits and underscores and cannot start with a digit.
- Names are case-sensitive: `total` and `Total` are different variables.
- Keywords such as `int`, `return` and `while` cannot be names.
- Use lowercase words joined by underscores: `total_marks`, `student_count`.
- Pick names that say what the value means: `seconds_per_day` is better than `x`.

## Uninitialised variables

A local variable that you do not initialise contains an unpredictable leftover value. Reading it is undefined behaviour.

```c
int total;                 // no value yet
printf("%d\n", total);     // WRONG: undefined behaviour
```

The compiler may warn with `-Wall`, but it is not required to. Always give a variable a value when you declare it:

```c
int total = 0;
```

## Common mistakes

- **Using a variable before declaring it.** The compiler reports the name as undeclared.
- **Using `=` where you meant `==`.** This is explored in module 5.
- **Single and double quotes confused.** `'A'` is a character; `"A"` is a string of two bytes (`A` and the terminator).
- **Declaring two variables with the same name** in one scope.

## Key points

- A variable has a type, a name and a value, and lives in memory.
- Initialise every variable when you declare it.
- Choose clear lowercase names with underscores.
'''

M4_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- choose the right basic data type for a value,
- use `sizeof` and `limits.h` to find sizes and limits,
- explain overflow and when it is undefined,
- declare constants with `const` and `#define`.

## The basic types

| Type | Holds | Typical size | Format |
|------|-------|--------------|--------|
| `char` | a single character or a small integer | 1 byte | `%c` or `%d` |
| `short` | a small integer | 2 bytes | `%hd` |
| `int` | a whole number | 4 bytes | `%d` |
| `long` | a larger whole number | 4 or 8 bytes | `%ld` |
| `long long` | a very large whole number | 8 bytes | `%lld` |
| `float` | a decimal number, about 7 digits of precision | 4 bytes | `%f` |
| `double` | a decimal number, about 15 digits of precision | 8 bytes | `%f` (print) |

Each integer type also has an `unsigned` form that holds only zero and positive numbers and has twice the positive range. The standard guarantees only minimum sizes, so use `sizeof` to find the real ones.

## Finding sizes and limits

```c
#include <limits.h>
#include <stdio.h>

int main(void) {
    printf("char      : %zu byte(s)\n", sizeof(char));
    printf("int       : %zu byte(s), max %d\n", sizeof(int), INT_MAX);
    printf("long long : %zu byte(s)\n", sizeof(long long));
    printf("double    : %zu byte(s)\n", sizeof(double));
    return 0;
}
```

On a typical 64-bit Linux, macOS or Windows computer the output is:

```text
char      : 1 byte(s)
int       : 4 byte(s), max 2147483647
long long : 8 byte(s)
double    : 8 byte(s)
```

`sizeof` yields a value of type `size_t`, and `%zu` is the correct format for it.

## Integer overflow

An integer type cannot hold a value larger than its maximum. For **signed** types such as `int`, going past the maximum is *undefined behaviour*. For **unsigned** types the value wraps around, which is defined.

```c
#include <stdio.h>

int main(void) {
    unsigned char counter = 250;
    for (int i = 0; i < 10; i++) {
        counter++;
    }
    printf("%u\n", (unsigned)counter);
    return 0;
}
```

`unsigned char` holds 0 to 255. Starting at 250 and adding ten gives 260, which wraps to 4:

```text
4
```

If a calculation might exceed `int`, use a wider type such as `long long` and check ranges before arithmetic.

## Precision of floating-point numbers

`float` and `double` store approximations. Many decimal fractions, such as 0.1, have no exact binary form, so never expect a long sequence of additions to be exact, and avoid comparing floating-point numbers for equality. Use `double` unless memory is a real concern.

## Constants

A constant is a name for a value that must not change.

```c
#include <stdio.h>

#define DAYS_IN_WEEK 7          /* a macro, replaced by the preprocessor */

int main(void) {
    const double pi = 3.14159;  /* a typed constant */
    double radius = 2.0;
    printf("Weeks have %d days\n", DAYS_IN_WEEK);
    printf("Area: %.2f\n", pi * radius * radius);
    return 0;
}
```

```text
Weeks have 7 days
Area: 12.57
```

Prefer `const` for values because the compiler checks the type and the debugger can show them. Trying to assign to a `const` variable is a compile error. Name macros in capital letters.

## Common mistakes

- **Wrong format specifier.** Printing a `double` with `%d` is undefined behaviour. Match every specifier to its type.
- **Integer division surprise.** `7 / 2` is `3`, not `3.5`, because both operands are integers (see module 5).
- **Assuming `char` is signed or unsigned.** It is implementation-defined; use `unsigned char` or `signed char` when it matters.
- **Comparing floats with `==`.** Compare the difference against a small tolerance.

## Key points

- Choose `int` for counts, `double` for measurements, `char` for characters.
- Use `sizeof` and `limits.h` rather than assuming sizes.
- Signed overflow is undefined; unsigned overflow wraps.
- Use `const` for values that must not change.
'''

M4_EX = r'''
## Exercises

### Exercise 1: a student record
Declare variables for a student's initial (`char`), age (`int`), marks (`double`) and print them in the form `R, 19, 82.50`.

### Exercise 2: sizes
Print the size in bytes of `short`, `int`, `long`, `float` and `double` on your computer.

### Exercise 3: constant rate
Declare a `const double` called `tax_rate` with value `0.18` and an `int` `price` of `200`. Print the tax, to two decimal places.

### Exercise 4: swap
Given `int a = 3;` and `int b = 8;`, swap their values using a third variable and print both.

### Exercise 5: find the error
What is wrong with this fragment and how do you fix it?

```c
int count;
count = count + 1;
```

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int main(void) {
    char initial = 'R';
    int age = 19;
    double marks = 82.5;
    printf("%c, %d, %.2f\n", initial, age, marks);
    return 0;
}
```

```text
R, 19, 82.50
```

**Exercise 2.**

```c
#include <stdio.h>

int main(void) {
    printf("short : %zu\n", sizeof(short));
    printf("int   : %zu\n", sizeof(int));
    printf("long  : %zu\n", sizeof(long));
    printf("float : %zu\n", sizeof(float));
    printf("double: %zu\n", sizeof(double));
    return 0;
}
```

Typical output on 64-bit Linux or macOS is 2, 4, 8, 4, 8. On 64-bit Windows `long` is 4.

**Exercise 3.**

```c
#include <stdio.h>

int main(void) {
    const double tax_rate = 0.18;
    int price = 200;
    printf("Tax: %.2f\n", price * tax_rate);
    return 0;
}
```

```text
Tax: 36.00
```

**Exercise 4.**

```c
#include <stdio.h>

int main(void) {
    int a = 3;
    int b = 8;
    int temp = a;
    a = b;
    b = temp;
    printf("a=%d b=%d\n", a, b);
    return 0;
}
```

```text
a=8 b=3
```

**Exercise 5.** `count` is read before it has a value, which is undefined behaviour. Initialise it: `int count = 0;`.
'''

M4_QZ = r'''
## Questions

1. What are the three things every variable has?
2. Which type would you use for a student's age, and which for a price with paise?
3. What is the difference between `'A'` and `"A"`?
4. What happens when a signed `int` goes past `INT_MAX`?
5. Which format specifier prints a `size_t` value?
6. Why is it risky to leave a local variable uninitialised?

## Answers

1. A type, a name and a value (stored at an address in memory).
2. `int` for the age and `double` for the price.
3. `'A'` is one character; `"A"` is a string of two bytes, the letter and a terminating zero.
4. It is undefined behaviour. Use a wider type or check before the calculation.
5. `%zu`.
6. It holds an unpredictable leftover value, and reading it is undefined behaviour.
'''

M5_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- use arithmetic, relational and logical operators,
- explain integer division and the remainder operator,
- distinguish `=` from `==`,
- use compound assignment and increment operators.

## Arithmetic operators

| Operator | Meaning | Example | Result |
|----------|---------|---------|--------|
| `+` | addition | `7 + 2` | `9` |
| `-` | subtraction | `7 - 2` | `5` |
| `*` | multiplication | `7 * 2` | `14` |
| `/` | division | `7 / 2` | `3` |
| `%` | remainder | `7 % 2` | `1` |

When **both** operands are integers, `/` discards the fraction. To get a decimal result at least one operand must be a floating-point number.

```c
#include <stdio.h>

int main(void) {
    int a = 7;
    int b = 2;
    printf("%d / %d = %d\n", a, b, a / b);
    printf("%d %% %d = %d\n", a, b, a % b);
    printf("%d / %.1f = %.2f\n", a, 2.0, a / 2.0);
    return 0;
}
```

```text
7 / 2 = 3
7 % 2 = 1
7 / 2.0 = 3.50
```

To print a literal percent sign write `%%`. The remainder operator works only on integers. Dividing an integer by zero is undefined behaviour, so check the divisor first.

## Compound assignment and increment

```c
#include <stdio.h>

int main(void) {
    int x = 10;
    x += 5;     // x = x + 5, now 15
    x *= 2;     // x = x * 2, now 30
    x -= 4;     // now 26
    x /= 5;     // now 5
    x++;        // now 6
    x--;        // now 5
    printf("%d\n", x);
    return 0;
}
```

```text
5
```

`x++` and `++x` both add one. As the *whole statement* they behave the same. They differ only when the result is used in a larger expression, which is a good reason to keep them as separate statements.

## Relational operators

They compare two values and produce `1` (true) or `0` (false): `==`, `!=`, `<`, `>`, `<=`, `>=`.

```c
#include <stdio.h>

int main(void) {
    int marks = 55;
    printf("%d\n", marks >= 40);
    printf("%d\n", marks == 100);
    printf("%d\n", marks != 0);
    return 0;
}
```

```text
1
0
1
```

In C, **any non-zero value counts as true and zero counts as false** when used as a condition.

## Logical operators

| Operator | Meaning |
|----------|---------|
| `&&` | AND: true if both sides are true |
| `\|\|` | OR: true if at least one side is true |
| `!` | NOT: reverses true and false |

`&&` and `||` use **short-circuit evaluation**: the right side is not evaluated when the left side already decides the result. This is useful and safe for guards such as `b != 0 && a / b > 2`, because the division is skipped when `b` is zero.

## Common mistakes

- **`=` instead of `==` in a condition.** `if (x = 5)` assigns 5 to `x` and is always true. The compiler warns with `-Wall`.
- **Integer division by accident.** `average = total / count` with two `int` operands loses the fraction.
- **Comparing floating-point numbers with `==`.** Use a tolerance.
- **Writing `a < b < c`.** It does not test that `b` lies between them; use `a < b && b < c`.

## Key points

- `/` on two integers truncates; `%` gives the remainder.
- `=` assigns, `==` compares, and any non-zero value is true.
- `&&` and `||` short-circuit.
'''

M5_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- predict the result of expressions using operator precedence,
- convert between types with casts and understand implicit conversion,
- use the bitwise operators for simple tasks,
- avoid the common sources of surprising results.

## Precedence and associativity

When an expression has several operators, C evaluates them in a fixed order.

| Higher to lower | Operators |
|-----------------|-----------|
| 1 | `++` `--` (postfix), function call, `[]` |
| 2 | `!` unary `-` unary `+` prefix `++` `--` cast, `sizeof` |
| 3 | `*` `/` `%` |
| 4 | `+` `-` |
| 5 | `<` `<=` `>` `>=` |
| 6 | `==` `!=` |
| 7 | `&&` |
| 8 | `\|\|` |
| 9 | `=` and compound assignment (right to left) |

You do not need to memorise the table. **Use brackets** to make the order obvious:

```c
#include <stdio.h>

int main(void) {
    int result = 2 + 3 * 4;          // 14, multiplication first
    int bracketed = (2 + 3) * 4;     // 20
    int ok = (5 > 3) && (2 + 2 == 4);
    printf("%d %d %d\n", result, bracketed, ok);
    return 0;
}
```

```text
14 20 1
```

## Type conversion

When operands have different types, C converts the smaller type to the larger one. An `int` mixed with a `double` becomes a `double`. Assigning a `double` to an `int` drops the fraction (it truncates towards zero).

A **cast** requests a conversion explicitly:

```c
#include <stdio.h>

int main(void) {
    int total = 17;
    int count = 4;
    double wrong = total / count;           // 4.00, integer division first
    double right = (double)total / count;   // 4.25
    int truncated = (int)8.99;              // 8
    printf("%.2f %.2f %d\n", wrong, right, truncated);
    return 0;
}
```

```text
4.00 4.25 8
```

The cast applies to `total` before the division, so the division is done in floating point.

## Bitwise operators

They work on the individual bits of integers.

| Operator | Meaning | Example (`a = 12`, `b = 10`) |
|----------|---------|------------------------------|
| `&` | AND | `a & b` is `8` |
| `\|` | OR | `a \| b` is `14` |
| `^` | XOR | `a ^ b` is `6` |
| `~` | NOT | `~a` flips every bit |
| `<<` | shift left | `1 << 3` is `8` |
| `>>` | shift right | `16 >> 2` is `4` |

A common use is a set of on/off flags in one number:

```c
#include <stdio.h>

int main(void) {
    unsigned int flags = 0;
    flags |= 1u << 0;            // switch bit 0 on
    flags |= 1u << 2;            // switch bit 2 on
    printf("flags = %u\n", flags);
    printf("bit 2 is %s\n", (flags & (1u << 2)) ? "on" : "off");
    flags &= ~(1u << 2);         // switch bit 2 off
    printf("flags = %u\n", flags);
    return 0;
}
```

```text
flags = 5
bit 2 is on
flags = 1
```

Use `unsigned` types for bit operations. Shifting a signed value into the sign bit, or shifting by more than the width of the type, is undefined.

## Common mistakes

- **Confusing `&` with `&&`.** `&` works on bits; `&&` is the logical operator.
- **Relying on the order of side effects.** `i = i++ + ++i;` has no defined result. Do not modify a variable twice in one expression.
- **Casting after the division.** `(double)(a / b)` has already lost the fraction.
- **Forgetting brackets** around a bit test: `flags & 4 == 4` is parsed as `flags & (4 == 4)`.

## Key points

- Use brackets rather than relying on precedence.
- `(double)total / count` performs a floating-point division; `(double)(total / count)` does not.
- Bitwise operators act on bits; use `unsigned` for them.
'''

M5_EX = r'''
## Exercises

### Exercise 1: average
Store the integers 18, 21 and 26 and print their average with two decimals. The correct answer is `21.67`.

### Exercise 2: even or odd
Print `1` if the number 17 is odd and `0` if it is even, using `%`.

### Exercise 3: predict
Work out the values printed:

```c
#include <stdio.h>

int main(void) {
    int a = 10, b = 3;
    printf("%d %d %d\n", a / b, a % b, a - b * 2);
    printf("%d %d\n", a > b && b > 5, a > b || b > 5);
    return 0;
}
```

### Exercise 4: minutes and seconds
Convert 3725 seconds into hours, minutes and seconds using `/` and `%`.

### Exercise 5: power of two
Use a shift to print `2` to the power of 10.

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int main(void) {
    int a = 18, b = 21, c = 26;
    double average = (a + b + c) / 3.0;
    printf("%.2f\n", average);
    return 0;
}
```

```text
21.67
```

**Exercise 2.**

```c
#include <stdio.h>

int main(void) {
    int n = 17;
    printf("%d\n", n % 2);
    return 0;
}
```

```text
1
```

**Exercise 3.** `10 / 3` is `3`, `10 % 3` is `1`, `10 - 3 * 2` is `4`. The second line: `a > b && b > 5` is false (`0`), `a > b || b > 5` is true (`1`).

```text
3 1 4
0 1
```

**Exercise 4.**

```c
#include <stdio.h>

int main(void) {
    int total = 3725;
    int hours = total / 3600;
    int minutes = (total % 3600) / 60;
    int seconds = total % 60;
    printf("%d h %d min %d s\n", hours, minutes, seconds);
    return 0;
}
```

```text
1 h 2 min 5 s
```

**Exercise 5.**

```c
#include <stdio.h>

int main(void) {
    printf("%d\n", 1 << 10);
    return 0;
}
```

```text
1024
```
'''

M5_QZ = r'''
## Questions

1. What is the value of `9 / 2` and of `9 % 2`?
2. What is the difference between `=` and `==`?
3. What does short-circuit evaluation mean for `&&`?
4. How do you make `17 / 4` produce `4.25`?
5. What is the result of `2 + 3 * 4`?
6. What is the difference between `&` and `&&`?

## Answers

1. `4` and `1`.
2. `=` assigns a value; `==` compares two values.
3. If the left side is false, the right side is not evaluated because the result is already known.
4. Make one operand floating-point: `17 / 4.0` or `(double)17 / 4`.
5. `14`, because multiplication binds tighter than addition.
6. `&` is the bitwise AND of the bits of two integers; `&&` is the logical AND of two conditions.
'''

MODULES = [
    {
        "n": 1,
        "title": "Introduction to C Programming",
        "description": "What C is, where it is used, how the language is standardised, and what to expect from a language that trusts the programmer.",
        "learn": [L("What is C?", 20, M1_L1), L("The C standards, strengths and risks", 20, M1_L2)],
        "practice": L("Hands-on exercises: first programs", 30, M1_EX),
        "check": L("Knowledge check: introduction", 10, M1_QZ),
    },
    {
        "n": 2,
        "title": "Setting Up the C Environment",
        "description": "Install a compiler and an editor, compile your first program and learn to read compiler messages.",
        "learn": [L("Install a compiler and compile your first program", 30, M2_L1)],
        "practice": L("Hands-on exercises: your toolchain", 25, M2_EX),
        "check": L("Knowledge check: environment", 10, M2_QZ),
    },
    {
        "n": 3,
        "title": "C Program Structure and Compilation",
        "description": "The parts of a C program, comments, the exit status, and the four stages that turn source code into an executable.",
        "learn": [L("The structure of a C program", 25, M3_L1), L("How compilation works", 25, M3_L2)],
        "practice": L("Hands-on exercises: structure and compilation", 30, M3_EX),
        "check": L("Knowledge check: structure and compilation", 10, M3_QZ),
    },
    {
        "n": 4,
        "title": "Variables and Data Types",
        "description": "Declare and initialise variables, choose data types, understand sizes, limits and overflow, and define constants.",
        "learn": [L("Variables and initialisation", 25, M4_L1), L("Data types, sizes, limits and constants", 35, M4_L2)],
        "practice": L("Hands-on exercises: variables and types", 40, M4_EX),
        "check": L("Knowledge check: variables and types", 10, M4_QZ),
    },
    {
        "n": 5,
        "title": "Operators and Expressions",
        "description": "Arithmetic, relational, logical and bitwise operators, precedence, and conversions between types.",
        "learn": [L("Arithmetic, relational and logical operators", 30, M5_L1), L("Precedence, casts and bitwise operators", 35, M5_L2)],
        "practice": L("Hands-on exercises: operators", 40, M5_EX),
        "check": L("Knowledge check: operators", 10, M5_QZ),
    },
]
