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
