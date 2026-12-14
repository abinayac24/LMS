## Learning objectives

By the end of this lesson you will be able to:

- change a caller's variable by passing its address,
- return several results through pointer parameters,
- use `const` pointer parameters for read-only data,
- explain why returning a pointer to a local variable is a bug.

## Pass by pointer

Arguments are copied (module 9), so a function cannot change the caller's variable. Pass a **pointer** instead: the pointer is copied, but it still points at the caller's variable.

```c
#include <stdio.h>

void swap(int *a, int *b) {
    int tmp = *a;
    *a = *b;
    *b = tmp;
}

int main(void) {
    int x = 3, y = 8;
    swap(&x, &y);
    printf("x=%d y=%d\n", x, y);
    return 0;
}
```

```text
x=8 y=3
```

This is exactly why `scanf` needs `&age`.

## Returning more than one value

A function returns one value, but pointer parameters can carry extra results out:

```c
#include <stdio.h>

int min_max(const int values[], size_t n, int *min_out, int *max_out) {
    if (n == 0 || min_out == NULL || max_out == NULL) {
        return 0;                       // failure
    }
    *min_out = values[0];
    *max_out = values[0];
    for (size_t i = 1; i < n; i++) {
        if (values[i] < *min_out) {
            *min_out = values[i];
        }
        if (values[i] > *max_out) {
            *max_out = values[i];
        }
    }
    return 1;                           // success
}

int main(void) {
    int data[] = {8, 3, 15, 6};
    int lo, hi;
    if (min_max(data, 4, &lo, &hi)) {
        printf("min %d, max %d\n", lo, hi);
    }
    return 0;
}
```

```text
min 3, max 15
```

The return value reports success and the pointers deliver the data. Validating the pointers first protects against a caller that passes `NULL`.

## const pointer parameters

A parameter such as `const int values[]` or `const char *text` promises that the function will not change the data. The compiler enforces it, and callers can see at a glance which functions only read.

```c
#include <stdio.h>

size_t count_char(const char *text, char target) {
    size_t count = 0;
    for (size_t i = 0; text[i] != '\0'; i++) {
        if (text[i] == target) {
            count++;
        }
    }
    return count;
}

int main(void) {
    printf("%zu\n", count_char("banana", 'a'));
    return 0;
}
```

```text
3
```

## Never return the address of a local variable

Local variables live in the function's stack frame, which is released when the function returns.

```c
int *make_number(void) {
    int n = 42;
    return &n;          // WRONG: n no longer exists after the return
}
```

The caller receives a **dangling pointer**. Using it is undefined behaviour: it might still show 42 for a while and then change. GCC warns with `-Wall`. Three correct ways to get data out of a function:

1. return the value itself,
2. fill a variable that the caller provides, through a pointer parameter,
3. allocate memory with `malloc` and document that the caller must `free` it (module 14).

## Pointers to pointers (a first look)

When a function must change a *pointer* of the caller, such as making it point to newly allocated memory, it needs a pointer to that pointer, written `int **`. You will use this form in module 14. For now remember: to change the caller's `T`, pass `T *`; to change the caller's `T *`, pass `T **`.

## Common mistakes

- **Passing `x` instead of `&x`**, or the reverse. The compiler warns about the mismatch.
- **Forgetting `*` when changing the value**: `a = 5` inside `swap` would change the local pointer only.
- **Not checking pointer parameters for `NULL`** in a function that is part of a public interface.
- **Returning the address of a local variable.**

## Key points

- To let a function change a variable, pass its address.
- Output parameters return extra results; `const` marks read-only inputs.
- A pointer to a local variable is invalid once the function returns.
