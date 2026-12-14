## Learning objectives

By the end of this lesson you will be able to:

- describe the stack and the heap and what each is used for,
- allocate memory with `malloc` and `calloc` and release it with `free`,
- check every allocation for failure,
- explain why the size of the allocation must be correct.

## Where data lives

![The memory layout of a running C program: code, globals, heap and stack](../../files/img/memory-layout.png)

| Region | Holds | Lifetime |
|--------|-------|----------|
| Code | the program's machine instructions | the whole run |
| Globals and statics | global and `static` variables | the whole run |
| **Stack** | local variables and function calls | until the function returns |
| **Heap** | memory you request with `malloc` | until you call `free` |

The stack is automatic and fast but its size is fixed and fairly small. The heap is large and flexible, but you manage it yourself. Use the heap when the amount of data is not known until the program runs, when it is very large, or when it must outlive the function that creates it.

## malloc and free

`malloc(n)` asks for `n` bytes and returns a pointer to them, or `NULL` if there is not enough memory. `free(p)` gives the memory back.

![The life of a heap allocation: malloc, check, use, free, set to NULL](../../files/img/malloc-free.png)

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    size_t n = 5;
    int *squares = malloc(n * sizeof *squares);
    if (squares == NULL) {
        fprintf(stderr, "Out of memory\n");
        return 1;
    }

    for (size_t i = 0; i < n; i++) {
        squares[i] = (int)(i * i);
    }
    for (size_t i = 0; i < n; i++) {
        printf("%d ", squares[i]);
    }
    printf("\n");

    free(squares);
    squares = NULL;
    return 0;
}
```

```text
0 1 4 9 16
```

Three habits shown here:

1. **`sizeof *squares`** instead of `sizeof(int)`: if you change the pointer's type, the size follows automatically.
2. **Check for `NULL`** after every allocation. Ignoring a failed allocation means dereferencing `NULL` later.
3. **`free` once, then set the pointer to `NULL`.** Freeing a `NULL` pointer does nothing, which makes accidental second frees harmless.

## calloc

`calloc(count, size)` allocates `count * size` bytes **and sets them all to zero**. It also checks that the multiplication does not overflow.

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *counts = calloc(4, sizeof *counts);
    if (counts == NULL) {
        return 1;
    }
    printf("%d %d %d %d\n", counts[0], counts[1], counts[2], counts[3]);
    free(counts);
    return 0;
}
```

```text
0 0 0 0
```

The memory from `malloc` is **not** initialised and holds leftover data. Never read it before you write it.

## Allocating strings and structures

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    char *name;
    int age;
} Person;

Person *person_create(const char *name, int age) {
    Person *p = malloc(sizeof *p);
    if (p == NULL) {
        return NULL;
    }
    p->name = malloc(strlen(name) + 1);        // +1 for the terminator
    if (p->name == NULL) {
        free(p);
        return NULL;
    }
    memcpy(p->name, name, strlen(name) + 1);
    p->age = age;
    return p;
}

void person_destroy(Person *p) {
    if (p != NULL) {
        free(p->name);
        free(p);
    }
}

int main(void) {
    Person *p = person_create("Asha", 21);
    if (p == NULL) {
        return 1;
    }
    printf("%s is %d\n", p->name, p->age);
    person_destroy(p);
    return 0;
}
```

```text
Asha is 21
```

Notice the **ownership** rule: whoever allocates is responsible for freeing, and a structure that owns memory gets a matching `destroy` function that frees the inner memory first and the structure last. If the second allocation fails, the first one is released, so nothing leaks.

## Common mistakes

- **Not checking for `NULL`.**
- **Allocating one byte too few for a string** (forgetting the `+ 1`).
- **Using `sizeof(p)` for a pointer** where you meant the size of what it points to: `malloc(sizeof(p))` allocates only a pointer's worth.
- **Reading `malloc`'d memory before writing it.**
- **Forgetting to `free`**, or freeing something that did not come from `malloc`.
- **Writing past the end of the allocation.** The heap does not stop you.

## Key points

- Stack variables are automatic; heap memory lives until you `free` it.
- Check the result of `malloc`, use `sizeof *ptr`, free once and set the pointer to `NULL`.
- The code that allocates owns the memory and must make sure it is released.
