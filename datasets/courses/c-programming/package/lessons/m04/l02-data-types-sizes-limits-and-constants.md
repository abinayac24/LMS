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
