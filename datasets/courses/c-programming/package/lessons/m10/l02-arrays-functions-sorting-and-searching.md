## Learning objectives

By the end of this lesson you will be able to:

- pass an array to a function together with its length,
- explain why an array parameter is really a pointer,
- use two-dimensional arrays,
- sort and search an array with simple algorithms.

## Arrays and functions

When you pass an array to a function, the function receives the **address of the first element**, not a copy. Two consequences:

1. the function can change the caller's elements,
2. the function does not know the length, so you must pass it.

```c
#include <stdio.h>

void print_array(const int values[], size_t n) {
    for (size_t i = 0; i < n; i++) {
        printf("%d ", values[i]);
    }
    printf("\n");
}

void double_all(int values[], size_t n) {
    for (size_t i = 0; i < n; i++) {
        values[i] *= 2;
    }
}

int main(void) {
    int data[] = {3, 6, 9};
    size_t n = sizeof data / sizeof data[0];

    print_array(data, n);
    double_all(data, n);
    print_array(data, n);
    return 0;
}
```

```text
3 6 9
6 12 18
```

`const int values[]` promises the function will not modify the array, and the compiler enforces it. Inside the function `sizeof values` would be the size of a pointer, not of the array, which is why `n` is passed.

## Two-dimensional arrays

A 2-D array is an array of arrays, stored row after row.

```c
#include <stdio.h>

int main(void) {
    int grid[2][3] = {
        {1, 2, 3},
        {4, 5, 6}
    };

    for (int r = 0; r < 2; r++) {
        for (int c = 0; c < 3; c++) {
            printf("%d ", grid[r][c]);
        }
        printf("\n");
    }
    printf("grid[1][2] = %d\n", grid[1][2]);
    return 0;
}
```

```text
1 2 3
4 5 6
grid[1][2] = 6
```

When passing a 2-D array to a function, every dimension except the first must be given: `void show(int g[][3], int rows)`.

## Bubble sort

Sorting arranges elements in order. Bubble sort repeatedly swaps neighbours that are out of order. It is simple and slow, so use it for learning; real programs use `qsort`.

```c
#include <stdio.h>

void bubble_sort(int a[], size_t n) {
    for (size_t pass = 0; pass + 1 < n; pass++) {
        for (size_t i = 0; i + 1 < n - pass; i++) {
            if (a[i] > a[i + 1]) {
                int tmp = a[i];
                a[i] = a[i + 1];
                a[i + 1] = tmp;
            }
        }
    }
}

int main(void) {
    int a[] = {42, 7, 19, 3, 25};
    size_t n = sizeof a / sizeof a[0];
    bubble_sort(a, n);
    for (size_t i = 0; i < n; i++) {
        printf("%d ", a[i]);
    }
    printf("\n");
    return 0;
}
```

```text
3 7 19 25 42
```

The conditions are written as `i + 1 < n` rather than `i < n - 1` so that an unsigned `n` of 0 cannot wrap around.

## Binary search

On a **sorted** array, binary search halves the range each step.

```c
#include <stdio.h>

int binary_search(const int a[], int n, int target) {
    int low = 0, high = n - 1;
    while (low <= high) {
        int mid = low + (high - low) / 2;
        if (a[mid] == target) {
            return mid;
        }
        if (a[mid] < target) {
            low = mid + 1;
        } else {
            high = mid - 1;
        }
    }
    return -1;
}

int main(void) {
    int a[] = {3, 7, 19, 25, 42};
    printf("19 is at %d\n", binary_search(a, 5, 19));
    printf("8 is at %d\n", binary_search(a, 5, 8));
    return 0;
}
```

```text
19 is at 2
8 is at -1
```

`low + (high - low) / 2` avoids the overflow that `(low + high) / 2` can cause with very large indices.

## Common mistakes

- **Using `sizeof` on an array parameter** to get its length.
- **Forgetting to pass the length.**
- **Binary search on unsorted data.**
- **Declaring a huge local array.** Local arrays live on the stack; very large ones can overflow it. Use dynamic memory (module 14).

## Key points

- An array argument is passed as the address of its first element; always pass the length too.
- Use `const` for read-only array parameters.
- 2-D arrays are stored row by row; binary search needs sorted data.
