## Learning objectives

By the end of this lesson you will be able to:

- explain what the preprocessor does before compilation,
- use `#include`, `#define` and conditional compilation,
- write function-like macros safely and know when not to,
- use include guards.

## What the preprocessor does

Before the compiler sees your code, the **preprocessor** handles every line that starts with `#`. It works on text: it pastes files in, replaces names and removes code that is switched off. It knows nothing about C types.

## #include

```c
#include <stdio.h>        // search the system header folders
#include "mathutil.h"     // search the current folder first, then the system
```

Use angle brackets for the standard library and quotes for your own headers.

## #define

An **object-like macro** replaces a name with text.

```c
#include <stdio.h>

#define MAX_STUDENTS 30
#define PROGRAM_NAME "Gradebook"

int main(void) {
    int marks[MAX_STUDENTS] = {0};
    printf("%s holds %zu students\n", PROGRAM_NAME, sizeof marks / sizeof marks[0]);
    return 0;
}
```

```text
Gradebook holds 30 students
```

Use capital letters for macros. Prefer `const` variables for typed values, and `enum` for a group of related integers, but a macro is still the right tool for an array size in older code and for conditional compilation.

## Function-like macros and their traps

A macro with parameters is substituted as text, which causes surprises.

```c
#include <stdio.h>

#define BAD_SQUARE(x) x * x
#define SQUARE(x) ((x) * (x))

int main(void) {
    printf("%d\n", BAD_SQUARE(1 + 2));
    printf("%d\n", SQUARE(1 + 2));
    return 0;
}
```

```text
5
9
```

`BAD_SQUARE(1 + 2)` becomes `1 + 2 * 1 + 2`, which is 5. Always put **every parameter and the whole expression in brackets**. A second trap is that a macro argument is evaluated each time it appears: `SQUARE(i++)` increments `i` twice, which is undefined behaviour. When you need a small function, write a real function:

```c
static inline int square(int x) {
    return x * x;
}
```

It has a type, checks its arguments and evaluates them once.

## Conditional compilation

`#if`, `#ifdef`, `#ifndef`, `#else` and `#endif` include or remove code. A classic use is debug output that you can switch on from the command line:

```c
#include <stdio.h>

int main(void) {
    int total = 0;
    for (int i = 1; i <= 3; i++) {
        total += i;
#ifdef DEBUG
        printf("debug: i=%d total=%d\n", i, total);
#endif
    }
    printf("Total: %d\n", total);
    return 0;
}
```

Compiled normally the output is:

```text
Total: 6
```

Compiled with `gcc -DDEBUG ...` (which defines `DEBUG`) it is:

```text
debug: i=1 total=1
debug: i=2 total=3
debug: i=3 total=6
Total: 6
```

You can also select code by platform, for example `#ifdef _WIN32`.

## Predefined macros

| Macro | Value |
|-------|-------|
| `__FILE__` | the name of the source file |
| `__LINE__` | the current line number |
| `__func__` | the name of the current function (not a macro, but available in C99) |
| `__DATE__`, `__TIME__` | when the file was compiled |

They are useful in a logging macro:

```c
#define LOG(msg) fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, (msg))
```

## Include guards

If the same header is included twice in one file, its declarations are repeated, which can be an error. An **include guard** prevents that:

```c
#ifndef MATHUTIL_H
#define MATHUTIL_H

/* declarations go here */

#endif /* MATHUTIL_H */
```

The first time the header is read, `MATHUTIL_H` is not defined, so the content is kept and the name is defined. On a second read the whole block is skipped. Give every header a guard.

## Common mistakes

- **Missing brackets in a macro.**
- **A semicolon at the end of an object-like macro:** `#define N 10;` pastes the `;` everywhere.
- **Macro arguments with side effects.**
- **A header without an include guard.**
- **Using macros where a function or `const` would be checked by the compiler.**

## Key points

- The preprocessor works on text before compilation.
- Parenthesise macro parameters; prefer `static inline` functions and `const`.
- Use `#ifdef` for optional code and include guards in every header.
