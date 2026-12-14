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
