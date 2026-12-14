## Learning objectives

By the end of this lesson you will be able to:

- define and call a function with parameters and a return value,
- declare a function with a prototype before it is used,
- explain pass by value,
- write functions that return nothing (`void`).

## Why functions

A **function** is a named, reusable block of code. Functions let you split a program into small pieces that you can write, test and understand one at a time, and they remove repeated code.

## Defining and calling

```c
#include <stdio.h>

int square(int n) {
    return n * n;
}

int main(void) {
    int a = square(5);
    printf("5 squared is %d\n", a);
    printf("9 squared is %d\n", square(9));
    return 0;
}
```

```text
5 squared is 25
9 squared is 81
```

A function definition has a **return type** (`int`), a **name** (`square`), a **parameter list** (`int n`) and a **body**. The caller supplies **arguments**; each argument is copied into the matching parameter.

## Prototypes

C reads a file from top to bottom, and a function must be known before it is called. Either define it above `main`, or put a **prototype** (a declaration without a body) at the top and the definition below:

```c
#include <stdio.h>

double average(int a, int b);     // prototype

int main(void) {
    printf("Average: %.1f\n", average(7, 10));
    return 0;
}

double average(int a, int b) {
    return (a + b) / 2.0;
}
```

```text
Average: 8.5
```

Prototypes are how functions in different files are shared (module 16).

## void functions and no parameters

A function that returns nothing uses `void`. Write `(void)` for an empty parameter list; in C, `()` means "unspecified arguments", which disables checking.

```c
#include <stdio.h>

void print_line(char symbol, int length) {
    for (int i = 0; i < length; i++) {
        putchar(symbol);
    }
    putchar('\n');
}

int main(void) {
    print_line('=', 20);
    printf("Report\n");
    print_line('=', 20);
    return 0;
}
```

```text
====================
Report
====================
```

## Pass by value

Arguments are **copied**. Changing a parameter inside the function does not change the caller's variable.

```c
#include <stdio.h>

void try_to_change(int n) {
    n = 99;
    printf("inside the function n is %d\n", n);
}

int main(void) {
    int x = 5;
    try_to_change(x);
    printf("x is still %d\n", x);
    return 0;
}
```

```text
inside the function n is 99
x is still 5
```

To let a function change the caller's variable, pass its address (module 12).

## Return values

A function can return only one value. A non-`void` function must return on every path. Reaching the closing brace of a non-`void` function and then using the result is undefined behaviour (except in `main`, which returns 0 automatically).

## Common mistakes

- **Calling a function before it is declared.** Add a prototype.
- **Ignoring the return value** of a function that reports errors.
- **Expecting a parameter change to reach the caller.**
- **Missing `return`** on one branch of an `if`.

## Key points

- A function has a return type, name, parameters and body; the prototype is its declaration.
- Arguments are passed by value.
- Use `void` for no return value and `(void)` for no parameters.
