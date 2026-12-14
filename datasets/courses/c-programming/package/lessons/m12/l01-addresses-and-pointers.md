## Learning objectives

By the end of this lesson you will be able to:

- explain what a memory address is,
- declare a pointer, take an address with `&` and follow it with `*`,
- use `NULL` and check a pointer before using it,
- name the three classic pointer errors.

## Variables live at addresses

Every variable occupies bytes in memory, and each byte has a numeric **address**. A **pointer** is a variable whose value is the address of another variable.

![A pointer variable holding the address of an int variable](../../files/img/pointer-memory.png)

| Syntax | Meaning |
|--------|---------|
| `int *p;` | `p` is a pointer to an `int` |
| `&age` | the address of `age` |
| `*p` | the variable `p` points to (**dereferencing**) |

```c
#include <stdio.h>

int main(void) {
    int age = 25;
    int *p = &age;

    printf("age = %d, *p = %d\n", age, *p);

    *p = 26;                              // changes age through the pointer
    printf("age is now %d\n", age);
    printf("p points to age: %d\n", p == &age);
    return 0;
}
```

```text
age = 25, *p = 25
age is now 26
p points to age: 1
```

`*p = 26;` writes to the memory `p` points at, which is `age`. Printing the address itself needs `%p` with a `void *` cast and gives a different value on each system and often on each run:

```c
printf("address of age: %p\n", (void *)&age);
```

## The type matters

A pointer's type tells the compiler how many bytes to read and how to interpret them. An `int *` reads an `int`; a `double *` reads a `double`. The pointers themselves are all the same size, typically 8 bytes on a 64-bit system:

```c
#include <stdio.h>

int main(void) {
    printf("%zu %zu\n", sizeof(int *), sizeof(double *));
    return 0;
}
```

```text
8 8
```

## NULL

`NULL` is a pointer value that points to nothing. Use it for "no object yet", and test before dereferencing:

```c
#include <stdio.h>

int main(void) {
    int *p = NULL;

    if (p == NULL) {
        printf("p points to nothing\n");
    } else {
        printf("value: %d\n", *p);
    }
    return 0;
}
```

```text
p points to nothing
```

Dereferencing `NULL` is undefined behaviour and normally terminates the program with a "segmentation fault".

## The three classic pointer errors

| Error | Example | What goes wrong |
|-------|---------|-----------------|
| Uninitialised pointer | `int *p; *p = 5;` | `p` holds garbage, so the write goes to a random address |
| Null pointer dereference | `int *p = NULL; *p = 5;` | writing to address zero crashes |
| Dangling pointer | pointer to a variable that no longer exists | reads or writes memory that now belongs to something else |

Defend against them: initialise every pointer (to an address or to `NULL`), test for `NULL` before use, and never keep a pointer to something whose lifetime has ended.

## const and pointers

```c
const int *p;       // can change where p points, cannot change the int through p
int *const q = &x;  // q always points to x, but the int can change
```

Read the declaration from right to left: `const int *p` is "p is a pointer to an int that is const".

## Common mistakes

- **Mixing up `*` in a declaration and `*` in an expression.** In `int *p` it means "pointer to"; in `*p = 3` it means "the thing p points to".
- **Writing `int *a, b;`**, which declares one pointer and one plain `int`.
- **Using a pointer after the object is gone.**
- **Printing a pointer with `%d`.** Use `%p` and cast to `void *`.

## Key points

- `&x` gives an address; `*p` follows a pointer.
- Initialise pointers, and check for `NULL` before dereferencing.
- Uninitialised, null and dangling pointers are the three errors to avoid.
