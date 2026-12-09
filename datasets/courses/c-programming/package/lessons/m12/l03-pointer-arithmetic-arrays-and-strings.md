## Learning objectives

By the end of this lesson you will be able to:

- explain the relationship between arrays and pointers,
- use pointer arithmetic to step through an array,
- subtract pointers and stay inside the valid range,
- rewrite common string functions with pointers.

## An array name is the address of its first element

In most expressions the name of an array **decays** to a pointer to its first element. Therefore `a[i]` means exactly `*(a + i)`.

```c
#include <stdio.h>

int main(void) {
    int a[] = {10, 20, 30, 40};
    int *p = a;                       // same as &a[0]

    printf("%d %d %d\n", *p, *(p + 1), p[2]);
    printf("a[3] = %d, *(a + 3) = %d\n", a[3], *(a + 3));
    return 0;
}
```

```text
10 20 30
a[3] = 40, *(a + 3) = 40
```

An array is **not** a pointer. `sizeof a` is the whole array (16 bytes here) whereas `sizeof p` is the size of one pointer. The two are interchangeable in most calls, which is why an array parameter is really a pointer.

## Pointer arithmetic

Adding `n` to a pointer moves it by `n` **elements**, not by `n` bytes. For an `int *`, `p + 1` is the address four bytes further on (when `int` is four bytes). The compiler multiplies by the element size for you.

```c
#include <stdio.h>

int main(void) {
    double prices[] = {1.5, 2.5, 3.5, 4.5};
    double total = 0.0;

    for (const double *p = prices; p < prices + 4; p++) {
        total += *p;
    }
    printf("Total: %.1f\n", total);
    return 0;
}
```

```text
Total: 12.0
```

`prices + 4` is one position past the last element. The standard allows you to compute and compare that address but **not to dereference it**.

## Valid pointer arithmetic

| Operation | Allowed when |
|-----------|--------------|
| `p + n`, `p - n` | the result stays inside the array or exactly one past its end |
| `p - q` | both point into the same array; the result has type `ptrdiff_t` |
| `p < q`, `p == q` | both point into the same array |
| `*p` | `p` points at a real element (not one past the end, not `NULL`) |

Anything else is undefined behaviour, even if it appears to work.

```c
#include <stdio.h>

int main(void) {
    int a[] = {5, 10, 15, 20, 25};
    int *first = &a[1];
    int *last = &a[4];

    printf("elements between: %td\n", last - first);
    printf("last is after first: %d\n", last > first);
    return 0;
}
```

```text
elements between: 3
last is after first: 1
```

## Strings and pointers

Because strings are `char` arrays, pointers walk them naturally. Here is `strlen` written with a pointer:

```c
#include <stdio.h>

size_t my_strlen(const char *s) {
    const char *p = s;
    while (*p != '\0') {
        p++;
    }
    return (size_t)(p - s);
}

int main(void) {
    printf("%zu\n", my_strlen("pointer"));
    return 0;
}
```

```text
7
```

And a copy that respects the destination size:

```c
#include <stdio.h>

size_t copy_text(char *dest, size_t dest_size, const char *src) {
    size_t i = 0;
    if (dest_size == 0) {
        return 0;
    }
    while (i + 1 < dest_size && src[i] != '\0') {
        dest[i] = src[i];
        i++;
    }
    dest[i] = '\0';
    return i;
}

int main(void) {
    char small[6];
    size_t n = copy_text(small, sizeof small, "pointers");
    printf("%s (%zu copied)\n", small, n);
    return 0;
}
```

```text
point (5 copied)
```

## Arrays of pointers

An array can hold pointers. This is how a list of strings is stored:

```c
#include <stdio.h>

int main(void) {
    const char *days[] = {"Mon", "Tue", "Wed"};
    for (int i = 0; i < 3; i++) {
        printf("%s\n", days[i]);
    }
    return 0;
}
```

```text
Mon
Tue
Wed
```

## Common mistakes

- **Walking past the end** of an array with a pointer.
- **Thinking `p + 1` adds one byte.** It adds one element.
- **Using `sizeof` on a pointer** that came from an array parameter.
- **Comparing or subtracting pointers** that belong to different arrays.
- **Dereferencing the one-past-the-end pointer.**

## Key points

- `a[i]` is `*(a + i)`; an array name decays to a pointer to its first element.
- Pointer arithmetic moves in whole elements and must stay within the array, or one past its end.
- Pointers are the natural way to step through strings.
