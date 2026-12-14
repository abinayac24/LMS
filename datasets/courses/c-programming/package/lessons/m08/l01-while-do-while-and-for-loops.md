## Learning objectives

By the end of this lesson you will be able to:

- write `while`, `do-while` and `for` loops,
- choose the right loop for a task,
- avoid infinite loops and off-by-one errors,
- accumulate totals and count items with loops.

## while

A `while` loop tests its condition **before** each pass. If the condition starts false, the body never runs.

```c
#include <stdio.h>

int main(void) {
    int n = 1;
    while (n <= 5) {
        printf("%d ", n);
        n++;
    }
    printf("\n");
    return 0;
}
```

```text
1 2 3 4 5
```

A loop needs three things: a starting value, a condition, and a change that moves towards ending. If the change is missing, the loop never stops.

## for

A `for` loop puts the three parts in one line: `for (start; condition; update)`. It is the usual choice when you know how many times to repeat.

```c
#include <stdio.h>

int main(void) {
    int sum = 0;
    for (int i = 1; i <= 10; i++) {
        sum += i;
    }
    printf("Sum of 1..10 = %d\n", sum);
    return 0;
}
```

```text
Sum of 1..10 = 55
```

The variable `i` declared in the loop header exists only inside the loop (C99 and later).

## do-while

A `do-while` loop tests **after** the body, so the body always runs at least once. It suits menus and input validation.

```c
#include <stdio.h>

int main(void) {
    int n;
    do {
        printf("Enter a number from 1 to 10: ");
        if (scanf("%d", &n) != 1) {
            return 1;
        }
    } while (n < 1 || n > 10);
    printf("You chose %d\n", n);
    return 0;
}
```

If the user types `0`, then `15`, then `4`, the prompt is shown three times (each typed answer ends with Enter, so each prompt appears on its own line) and the program finishes with:

```text
You chose 4
```

## Choosing a loop

| Situation | Loop |
|-----------|------|
| Known number of repetitions, counting | `for` |
| Repeat while something is true, maybe zero times | `while` |
| Must run at least once | `do-while` |

## Counting down, and steps

```c
#include <stdio.h>

int main(void) {
    for (int i = 10; i > 0; i -= 3) {
        printf("%d ", i);
    }
    printf("\n");
    return 0;
}
```

```text
10 7 4 1
```

## Off-by-one errors

The most frequent loop mistake is running one time too many or too few. For `n` items numbered from 0, the correct pattern is `for (int i = 0; i < n; i++)`. Using `<=` would process `n + 1` items, one past the end. Say the first and last values aloud to check: "from 0 up to but not including n".

## Common mistakes

- **Infinite loop.** A forgotten update: `while (n <= 5) { printf(...); }`. Stop a runaway program with Ctrl+C.
- **A semicolon after the header.** `for (...);` makes the body empty.
- **Changing the loop variable inside the body** in a way that skips the end condition.
- **Using a floating-point loop counter.** `for (double x = 0; x != 1; x += 0.1)` may never hit exactly 1.

## Key points

- `for` counts, `while` tests first, `do-while` runs at least once.
- Every loop needs a start, a condition and a change that reaches the end.
- Use `i < n` for zero-based counting.
