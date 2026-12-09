## Learning objectives

By the end of this lesson you will be able to:

- write `if`, `else if` and `else` statements,
- build conditions with relational and logical operators,
- nest conditions and avoid the dangling `else`,
- always use braces.

## The if statement

A condition is any expression; zero is false and non-zero is true. The body runs only when the condition is true.

```c
#include <stdio.h>

int main(void) {
    int marks = 72;

    if (marks >= 40) {
        printf("Pass\n");
    } else {
        printf("Fail\n");
    }
    return 0;
}
```

```text
Pass
```

## A chain of conditions

Use `else if` when there are several mutually exclusive cases. The first true condition wins and the rest are skipped, so order matters.

```c
#include <stdio.h>

int main(void) {
    int marks = 72;
    char grade;

    if (marks >= 90) {
        grade = 'A';
    } else if (marks >= 75) {
        grade = 'B';
    } else if (marks >= 60) {
        grade = 'C';
    } else if (marks >= 40) {
        grade = 'D';
    } else {
        grade = 'F';
    }
    printf("Marks %d -> grade %c\n", marks, grade);
    return 0;
}
```

```text
Marks 72 -> grade C
```

Because the conditions are tested from the top, `marks >= 60` does not need to say `marks < 75`: that case was already handled above.

## Combining conditions

```c
#include <stdio.h>

int main(void) {
    int age = 17;
    int has_permission = 1;

    if (age >= 18 || (age >= 16 && has_permission)) {
        printf("May enter\n");
    } else {
        printf("May not enter\n");
    }
    return 0;
}
```

```text
May enter
```

To test a range write both ends: `if (n >= 1 && n <= 10)`.

## Always use braces

C lets you omit the braces for a single statement, and that invites a classic bug:

```c
if (balance < 0)
    printf("Overdrawn\n");
    printf("Contact the bank\n");   // runs ALWAYS, despite the indentation
```

Indentation means nothing to the compiler. With braces the intent is explicit and adding a second statement later is safe.

## Nested conditions and the dangling else

An `else` belongs to the nearest unmatched `if`. Braces remove any doubt:

```c
if (a > 0) {
    if (b > 0) {
        printf("both positive\n");
    } else {
        printf("a positive, b not\n");
    }
}
```

## Common mistakes

- **`=` instead of `==`.** `if (n = 0)` assigns and is always false.
- **A stray semicolon.** `if (x > 5);` ends the `if` immediately, and the following block always runs.
- **Comparing strings with `==`.** It compares addresses, not text. Use `strcmp` (module 11).
- **Wrong order of a chain.** Testing `marks >= 40` before `marks >= 90` would give every passing student a D.

## Key points

- Zero is false; non-zero is true.
- The first true branch of an `if`/`else if` chain runs.
- Use braces every time.
