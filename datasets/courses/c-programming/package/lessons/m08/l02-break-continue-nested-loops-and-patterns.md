## Learning objectives

By the end of this lesson you will be able to:

- leave a loop early with `break` and skip a pass with `continue`,
- write nested loops and predict how often the inner body runs,
- print patterns and tables with nested loops,
- implement common loop patterns: totals, counting, finding a maximum, search.

## break and continue

`break` leaves the loop completely. `continue` skips the rest of this pass and goes to the next one.

```c
#include <stdio.h>

int main(void) {
    for (int i = 1; i <= 10; i++) {
        if (i % 2 == 0) {
            continue;       // skip even numbers
        }
        if (i > 7) {
            break;          // stop after 7
        }
        printf("%d ", i);
    }
    printf("\n");
    return 0;
}
```

```text
1 3 5 7
```

In a `for` loop `continue` still runs the update step (`i++`). In a `while` loop be careful: if the update is at the end of the body, `continue` would skip it and loop forever.

## A search with break

```c
#include <stdio.h>

int main(void) {
    int values[] = {4, 9, 15, 22, 31};
    int count = (int)(sizeof values / sizeof values[0]);
    int target = 22;
    int found_at = -1;

    for (int i = 0; i < count; i++) {
        if (values[i] == target) {
            found_at = i;
            break;
        }
    }
    if (found_at >= 0) {
        printf("%d found at index %d\n", target, found_at);
    } else {
        printf("%d not found\n", target);
    }
    return 0;
}
```

```text
22 found at index 3
```

## Nested loops

An inner loop runs completely for every pass of the outer loop. With 3 outer and 4 inner passes, the inner body runs 12 times.

```c
#include <stdio.h>

int main(void) {
    for (int row = 1; row <= 4; row++) {
        for (int col = 1; col <= row; col++) {
            printf("* ");
        }
        printf("\n");
    }
    return 0;
}
```

```text
*
* *
* * *
* * * *
```

A multiplication table:

```c
#include <stdio.h>

int main(void) {
    for (int i = 1; i <= 3; i++) {
        for (int j = 1; j <= 5; j++) {
            printf("%4d", i * j);
        }
        printf("\n");
    }
    return 0;
}
```

```text
   1   2   3   4   5
   2   4   6   8  10
   3   6   9  12  15
```

`break` leaves only the **innermost** loop. To leave several loops, use a flag variable or move the loops into a function and `return`.

## Standard loop patterns

| Pattern | Idea |
|---------|------|
| Total | start `sum = 0`, add each value |
| Count | start `count = 0`, add 1 when a condition holds |
| Maximum | start with the first value, replace when a larger one is seen |
| Search | stop with `break` when found, remember the position |

```c
#include <stdio.h>

int main(void) {
    int marks[] = {56, 78, 91, 45, 67};
    int n = (int)(sizeof marks / sizeof marks[0]);
    int total = 0, passed = 0, best = marks[0];

    for (int i = 0; i < n; i++) {
        total += marks[i];
        if (marks[i] >= 50) {
            passed++;
        }
        if (marks[i] > best) {
            best = marks[i];
        }
    }
    printf("Total %d, average %.1f, passed %d, best %d\n", total, (double)total / n, passed, best);
    return 0;
}
```

```text
Total 337, average 67.4, passed 4, best 91
```

## Common mistakes

- **Starting the maximum at 0.** It fails when all values are negative. Start with the first element.
- **`break` in a nested loop** that only leaves the inner loop.
- **Integer division in the average.** Cast to `double` first.
- **Modifying the array size** inside the loop that walks it.

## Key points

- `break` exits the loop; `continue` goes to the next pass.
- A nested loop's inner body runs outer times inner times.
- Total, count, maximum and search are the building blocks of most loops.
