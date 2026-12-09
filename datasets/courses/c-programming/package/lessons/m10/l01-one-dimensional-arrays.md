## Learning objectives

By the end of this lesson you will be able to:

- declare, initialise and index an array,
- explain how an array is stored in memory,
- compute the number of elements with `sizeof`,
- explain why an out-of-range index is dangerous.

## What is an array

An **array** is a fixed number of values of the same type stored one after another in memory. Each value is an **element**, reached by an **index** that starts at **0**.

![An array of five ints stored in consecutive memory cells](../../files/img/array-memory.png)

```c
#include <stdio.h>

int main(void) {
    int marks[5] = {10, 20, 30, 40, 50};

    printf("First: %d\n", marks[0]);
    printf("Last: %d\n", marks[4]);

    marks[2] = 35;
    printf("Changed third: %d\n", marks[2]);
    return 0;
}
```

```text
First: 10
Last: 50
Changed third: 35
```

An array of size `n` has valid indices `0` to `n - 1`.

## Initialisation

```c
int a[5] = {1, 2, 3, 4, 5};     // all given
int b[] = {7, 8, 9};            // size 3 deduced
int c[5] = {1, 2};              // 1 2 0 0 0: the rest become zero
int d[5] = {0};                 // all zero
int e[5];                       // NOT initialised: garbage values
```

A local array without an initialiser contains leftover values, just like a local variable.

## Walking an array

```c
#include <stdio.h>

int main(void) {
    int scores[] = {72, 88, 65, 91};
    size_t count = sizeof scores / sizeof scores[0];
    int total = 0;

    for (size_t i = 0; i < count; i++) {
        total += scores[i];
    }
    printf("Elements: %zu, total: %d, average: %.2f\n", count, total, (double)total / (double)count);
    return 0;
}
```

```text
Elements: 4, total: 316, average: 79.00
```

`sizeof scores` is the total bytes (16), `sizeof scores[0]` the bytes of one element (4), so the division gives the element count. This works only where the compiler knows the array's real size, not inside a function that received it as a parameter (see the next lesson).

## Arrays in memory

Elements are consecutive, so element `i` is at the start address plus `i * sizeof(element)`. That is why indexing is fast, and also why C does no checking: `marks[100]` is simply another address.

## Out-of-bounds access

```c
int marks[5] = {10, 20, 30, 40, 50};
marks[5] = 60;      // WRONG: index 5 is one past the end
```

Writing outside the array overwrites whatever lies next to it: another variable, a return address, or unmapped memory. Reading outside returns garbage. Both are **undefined behaviour**, and the program may appear to work. This is the cause of many real-world security vulnerabilities (**buffer overflow**). You, not the compiler, must keep every index in range.

## Common mistakes

- **Using `<= size` in the loop**, reading one element too many.
- **Thinking the first index is 1.**
- **Using an index that comes from user input without checking** `0 <= i && i < size`.
- **Assigning one array to another** with `=`. It is not allowed; copy element by element or use `memcpy`.

## Key points

- Indices run from 0 to size - 1.
- `sizeof array / sizeof array[0]` gives the element count where the array is visible.
- C does not check bounds: staying inside the array is your job.
