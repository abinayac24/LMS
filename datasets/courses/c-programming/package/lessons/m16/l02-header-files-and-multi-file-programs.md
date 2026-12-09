## Learning objectives

By the end of this lesson you will be able to:

- split a program into a header and several source files,
- decide what belongs in a header and what does not,
- compile and link several files together,
- use `static` to keep helpers private to one file.

## Why split a program

A larger program is easier to read, test and share when it is divided into modules, each with one purpose. In C a module is usually a pair of files:

| File | Contains |
|------|----------|
| `name.h` (header) | the **interface**: function prototypes, type definitions, constants |
| `name.c` (source) | the **implementation**: the function bodies |

Other files include the header to learn what is available; the linker joins the compiled sources.

## Example: a small maths module

The header declares what the module offers:

```c
/* file: mathutil.h */
#ifndef MATHUTIL_H
#define MATHUTIL_H

int clamp(int value, int low, int high);
long sum_to(int n);

#endif /* MATHUTIL_H */
```

The source file implements it. It includes its own header so that the compiler checks that the definitions match the prototypes:

```c
/* file: mathutil.c */
#include "mathutil.h"

static int is_valid_range(int low, int high) {
    return low <= high;
}

int clamp(int value, int low, int high) {
    if (!is_valid_range(low, high)) {
        return value;
    }
    if (value < low) {
        return low;
    }
    if (value > high) {
        return high;
    }
    return value;
}

long sum_to(int n) {
    long total = 0;
    for (int i = 1; i <= n; i++) {
        total += i;
    }
    return total;
}
```

The program uses it:

```c
/* file: main.c */
#include <stdio.h>
#include "mathutil.h"

int main(void) {
    printf("clamp(150, 0, 100) = %d\n", clamp(150, 0, 100));
    printf("clamp(-5, 0, 100) = %d\n", clamp(-5, 0, 100));
    printf("sum_to(100) = %ld\n", sum_to(100));
    return 0;
}
```

Compile both sources and link them in one command:

```text
gcc -std=c17 -Wall -Wextra -o app main.c mathutil.c
./app
```

```text
clamp(150, 0, 100) = 100
clamp(-5, 0, 100) = 0
sum_to(100) = 5050
```

Or compile separately, which matters for large projects because only changed files need to be rebuilt:

```text
gcc -std=c17 -Wall -Wextra -c main.c
gcc -std=c17 -Wall -Wextra -c mathutil.c
gcc -o app main.o mathutil.o
```

## What belongs in a header

| Put in a header | Do not put in a header |
|-----------------|------------------------|
| function prototypes | function bodies (except `static inline`) |
| `typedef`, `struct`, `enum` definitions | variable definitions such as `int count = 0;` |
| `#define` constants and macros | code that runs |
| `extern` declarations for shared globals | `#include` of another `.c` file |

A variable defined in a header would be defined once in every file that includes it, and the linker reports **multiple definition** errors.

## static for private helpers

A function declared `static` at file level is visible only inside its file. `is_valid_range` above cannot be called from `main.c`, and another file can define its own function with the same name without a clash. Make every helper that is not part of the interface `static`.

## Sharing a global (rarely)

If two files must share a global variable, define it in one `.c` file and declare it in the header with `extern`:

```c
/* in config.h */
extern int verbose;

/* in config.c */
int verbose = 0;
```

Prefer passing values as parameters; shared globals make a program hard to follow.

## Common mistakes

- **Forgetting to list every `.c` file** in the compile command: the linker reports `undefined reference`.
- **A prototype that does not match the definition**, which the compiler catches only if the `.c` file includes its own header.
- **Defining a variable in a header.**
- **No include guard.**
- **A circular include** where two headers include each other. Use a forward declaration, or restructure.

## Key points

- A header states the interface; the source file provides the implementation.
- Compile every source file and link the results.
- Use include guards in headers and `static` for private functions.
