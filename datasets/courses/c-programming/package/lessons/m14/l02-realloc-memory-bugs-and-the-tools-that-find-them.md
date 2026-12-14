## Learning objectives

By the end of this lesson you will be able to:

- grow an allocation safely with `realloc`,
- recognise memory leaks, use-after-free, double free and heap buffer overflow,
- apply simple rules that prevent them,
- use AddressSanitizer and Valgrind to find them.

## Growing memory with realloc

`realloc(p, new_size)` resizes an allocation. It may move the data to a new place, so always use the pointer it returns. If it fails it returns `NULL` and the **old block is still valid**, so never assign the result straight back to your only pointer:

```c
p = realloc(p, bigger);          // WRONG: if it fails, p is NULL and the old block is leaked
```

Use a temporary instead. Here is a growable array, the basis of many real programs:

```c
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    int *data;
    size_t size;
    size_t capacity;
} IntList;

int list_push(IntList *list, int value) {
    if (list->size == list->capacity) {
        size_t new_capacity = (list->capacity == 0) ? 2 : list->capacity * 2;
        int *bigger = realloc(list->data, new_capacity * sizeof *bigger);
        if (bigger == NULL) {
            return 0;                       // list->data is still valid
        }
        list->data = bigger;
        list->capacity = new_capacity;
    }
    list->data[list->size] = value;
    list->size++;
    return 1;
}

int main(void) {
    IntList list = {NULL, 0, 0};
    long sum = 0;

    for (int i = 1; i <= 10; i++) {
        if (!list_push(&list, i)) {
            free(list.data);
            return 1;
        }
    }
    for (size_t i = 0; i < list.size; i++) {
        sum += list.data[i];
    }
    printf("size=%zu capacity=%zu sum=%ld\n", list.size, list.capacity, sum);
    free(list.data);
    return 0;
}
```

```text
size=10 capacity=16 sum=55
```

Doubling the capacity means that growing is rare, so pushing is fast on average. The capacity went 2, 4, 8, 16.

## The four memory bugs

| Bug | What it is | Typical effect |
|-----|------------|----------------|
| **Memory leak** | memory is allocated and never freed, and the last pointer is lost | a long-running program grows until it is killed |
| **Use after free** | using a pointer after `free` | reads stale data or corrupts someone else's memory |
| **Double free** | calling `free` twice on the same pointer | heap corruption, often a crash |
| **Heap buffer overflow** | writing past the end of an allocation | corrupts the heap, a classic security hole |

Each of these fragments is a mistake. Study them, but do not copy them:

```c
void leak(void) {
    int *p = malloc(100 * sizeof *p);
    p[0] = 1;
}                                   // p goes out of scope: the 400 bytes are lost

int *use_after_free(void) {
    int *p = malloc(sizeof *p);
    *p = 7;
    free(p);
    return p;                       // the caller receives a dangling pointer
}

void double_free(void) {
    int *p = malloc(sizeof *p);
    free(p);
    free(p);                        // undefined behaviour
}

void overflow(void) {
    int *a = malloc(4 * sizeof *a);
    a[4] = 1;                       // one past the end of a 4-element block
    free(a);
}
```

None of them is necessarily reported when you run the program. They may appear to work for months.

## Rules that prevent them

1. **Every `malloc` has exactly one `free`**, on every path, including early returns and error paths.
2. **Decide who owns each block** and write it in a comment. The owner frees.
3. **Set a pointer to `NULL` after `free`**, so that a second `free` is harmless and a use-after-free fails loudly.
4. **Keep the size next to the pointer** (a `size` field or a parameter) and check every index against it.
5. **Allocate and free in matching places**: a `create` function with a `destroy` function.
6. **Do not keep copies of a pointer** that you are about to free or `realloc`; the copies dangle.

## A clean error path

When a function allocates several things, release what you already have if a later step fails:

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *a = malloc(100 * sizeof *a);
    int *b = malloc(100 * sizeof *b);
    if (a == NULL || b == NULL) {
        free(a);                    // free(NULL) is allowed
        free(b);
        fprintf(stderr, "Out of memory\n");
        return 1;
    }
    a[0] = 1;
    b[0] = 2;
    printf("%d\n", a[0] + b[0]);
    free(a);
    free(b);
    return 0;
}
```

```text
3
```

## Finding the bugs with tools

You cannot rely on eyes alone. Two tools find these bugs for you.

**AddressSanitizer** is built into GCC and Clang. Compile with it and run normally:

```text
gcc -std=c17 -g -fsanitize=address,undefined -o program program.c
./program
```

It stops at the first invalid access and prints the kind of error (for example `heap-buffer-overflow` or `heap-use-after-free`), the line where it happened and the line where the memory was allocated. It also reports leaks when the program exits.

**Valgrind** runs an unmodified, `-g` compiled program on Linux and reports invalid reads and writes and leaks (`valgrind --leak-check=full ./program`). The two tools have the same goal; use whichever is available. AddressSanitizer is available in GCC and Clang on Linux, in Clang on macOS and in Microsoft's Visual C++ compiler on Windows. If your toolchain does not include it (for example the MinGW-w64 GCC from MSYS2), run the program under Valgrind in WSL or on a Linux machine.

Use them on every program from this module on. A clean run, with no errors and no leaks, is the standard to aim for.

## Common mistakes

- **`p = realloc(p, n)`** that loses the original on failure.
- **Freeing a pointer into the middle of a block** or one that was not returned by `malloc`.
- **Using memory after the function that owns it has freed it.**
- **Calling `free` on a stack variable or on a string literal.**

## Key points

- Use a temporary pointer with `realloc`.
- Leaks, use-after-free, double free and overflow are the four heap bugs; ownership and `NULL` after `free` prevent most of them.
- Run AddressSanitizer or Valgrind on your programs.
