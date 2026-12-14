## Exercises

### Exercise 1: statistics
Given an array of eight integers, print the minimum, maximum and average.

### Exercise 2: reverse in place
Write `void reverse(int a[], size_t n)` that reverses an array, and test it.

### Exercise 3: count occurrences
Write `int count_value(const int a[], size_t n, int v)`.

### Exercise 4: matrix sum
Add two 2x2 matrices and print the result.

### Exercise 5: second largest
Find the second largest value of an array without sorting it.

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int main(void) {
    int a[] = {14, 3, 27, 9, 31, 8, 20, 6};
    size_t n = sizeof a / sizeof a[0];
    int min = a[0], max = a[0], total = 0;
    for (size_t i = 0; i < n; i++) {
        if (a[i] < min) {
            min = a[i];
        }
        if (a[i] > max) {
            max = a[i];
        }
        total += a[i];
    }
    printf("min %d, max %d, average %.2f\n", min, max, (double)total / (double)n);
    return 0;
}
```

```text
min 3, max 31, average 14.75
```

**Exercise 2.**

```c
#include <stdio.h>

void reverse(int a[], size_t n) {
    for (size_t i = 0; i < n / 2; i++) {
        int tmp = a[i];
        a[i] = a[n - 1 - i];
        a[n - 1 - i] = tmp;
    }
}

int main(void) {
    int a[] = {1, 2, 3, 4, 5};
    reverse(a, 5);
    for (int i = 0; i < 5; i++) {
        printf("%d ", a[i]);
    }
    printf("\n");
    return 0;
}
```

```text
5 4 3 2 1
```

**Exercise 3.**

```c
#include <stdio.h>

int count_value(const int a[], size_t n, int v) {
    int count = 0;
    for (size_t i = 0; i < n; i++) {
        if (a[i] == v) {
            count++;
        }
    }
    return count;
}

int main(void) {
    int a[] = {4, 2, 4, 4, 1};
    printf("%d\n", count_value(a, 5, 4));
    return 0;
}
```

```text
3
```

**Exercise 4.**

```c
#include <stdio.h>

int main(void) {
    int a[2][2] = {{1, 2}, {3, 4}};
    int b[2][2] = {{10, 20}, {30, 40}};
    for (int r = 0; r < 2; r++) {
        for (int c = 0; c < 2; c++) {
            printf("%d ", a[r][c] + b[r][c]);
        }
        printf("\n");
    }
    return 0;
}
```

```text
11 22
33 44
```

**Exercise 5.** Track the largest and second largest in one pass:

```c
#include <stdio.h>

int main(void) {
    int a[] = {12, 45, 7, 45, 30};
    int first = a[0], second = a[0];
    int have_second = 0;
    for (int i = 1; i < 5; i++) {
        if (a[i] > first) {
            second = first;
            first = a[i];
            have_second = 1;
        } else if (a[i] < first && (!have_second || a[i] > second)) {
            second = a[i];
            have_second = 1;
        }
    }
    printf("second largest: %d\n", second);
    return 0;
}
```

```text
second largest: 30
```
