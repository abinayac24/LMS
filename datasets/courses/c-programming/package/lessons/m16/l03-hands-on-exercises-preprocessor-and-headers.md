## Exercises

### Exercise 1: safe macros
Write `MAX(a, b)` and `ABS(x)` macros with all brackets in place. Then show one case where `MAX(i++, j)` behaves badly and replace it with an inline function.

### Exercise 2: debug switch
Add an `#ifdef TRACE` section to a program that prints each loop pass. Show the output both with and without `-DTRACE`.

### Exercise 3: a string module
Create `strutil.h` and `strutil.c` with `size_t count_char(const char *s, char c)`, and use it from `main.c`.

### Exercise 4: find the error
A header `point.h` contains `int origin_x = 0;` and is included by two `.c` files. What happens when you link, and how do you fix it?

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

#define MAX(a, b) (((a) > (b)) ? (a) : (b))
#define ABS(x) (((x) < 0) ? -(x) : (x))

static inline int max_int(int a, int b) {
    return (a > b) ? a : b;
}

int main(void) {
    int i = 5, j = 3;
    printf("%d %d\n", MAX(4, 9), ABS(-7));
    printf("%d\n", max_int(i++, j));
    printf("i is %d\n", i);
    return 0;
}
```

```text
9 7
5
i is 6
```

With `MAX(i++, j)` the macro would write `i++` twice (once in the comparison and once in the result), incrementing `i` twice and possibly returning the wrong value. The inline function evaluates each argument once.

**Exercise 2.**

```c
#include <stdio.h>

int main(void) {
    int sum = 0;
    for (int i = 1; i <= 3; i++) {
        sum += i * i;
#ifdef TRACE
        printf("trace: i=%d sum=%d\n", i, sum);
#endif
    }
    printf("sum of squares: %d\n", sum);
    return 0;
}
```

Without `-DTRACE`:

```text
sum of squares: 14
```

With `-DTRACE`:

```text
trace: i=1 sum=1
trace: i=2 sum=5
trace: i=3 sum=14
sum of squares: 14
```

**Exercise 3.**

```c
/* file: strutil.h */
#ifndef STRUTIL_H
#define STRUTIL_H

#include <stddef.h>

size_t count_char(const char *s, char c);

#endif /* STRUTIL_H */
```

```c
/* file: strutil.c */
#include "strutil.h"

size_t count_char(const char *s, char c) {
    size_t count = 0;
    for (; *s != '\0'; s++) {
        if (*s == c) {
            count++;
        }
    }
    return count;
}
```

```c
/* file: main.c */
#include <stdio.h>
#include "strutil.h"

int main(void) {
    printf("%zu\n", count_char("mississippi", 's'));
    return 0;
}
```

Build with `gcc -std=c17 -Wall -Wextra -o app main.c strutil.c`.

```text
4
```

**Exercise 4.** Each `.c` file that includes `point.h` gets its own definition of `origin_x`, and the linker stops with `multiple definition of origin_x`. Declare it in the header with `extern int origin_x;` and define it (`int origin_x = 0;`) in exactly one `.c` file.
