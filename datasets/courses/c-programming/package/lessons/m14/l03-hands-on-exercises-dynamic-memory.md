## Exercises

### Exercise 1: average of n numbers
Allocate an array of `double` with `calloc`, fill it with the values 2.5, 3.5, 4.0, 6.0, print the average and free it.

### Exercise 2: duplicate a string
Write `char *copy_string(const char *s)` that returns a heap copy. Check for failure and free the copy in `main`.

### Exercise 3: a stack of integers
Use the `IntList` idea from the lesson to add `int list_pop(IntList *list, int *out)` that removes the last element.

### Exercise 4: find the leak
Explain what is wrong and fix it:

```c
#include <stdio.h>
#include <stdlib.h>

char *make_label(int n) {
    char *buf = malloc(16);
    snprintf(buf, 16, "item-%d", n);
    return buf;
}

int main(void) {
    for (int i = 0; i < 3; i++) {
        printf("%s\n", make_label(i));
    }
    return 0;
}
```

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    size_t n = 4;
    double *v = calloc(n, sizeof *v);
    if (v == NULL) {
        return 1;
    }
    v[0] = 2.5;
    v[1] = 3.5;
    v[2] = 4.0;
    v[3] = 6.0;
    double total = 0.0;
    for (size_t i = 0; i < n; i++) {
        total += v[i];
    }
    printf("Average: %.3f\n", total / (double)n);
    free(v);
    return 0;
}
```

```text
Average: 4.000
```

**Exercise 2.**

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

char *copy_string(const char *s) {
    size_t len = strlen(s) + 1;
    char *copy = malloc(len);
    if (copy == NULL) {
        return NULL;
    }
    memcpy(copy, s, len);
    return copy;
}

int main(void) {
    char *c = copy_string("heap text");
    if (c == NULL) {
        return 1;
    }
    printf("%s\n", c);
    free(c);
    return 0;
}
```

```text
heap text
```

**Exercise 3.**

```c
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    int *data;
    size_t size;
    size_t capacity;
} IntList;

int list_pop(IntList *list, int *out) {
    if (list->size == 0) {
        return 0;
    }
    list->size--;
    *out = list->data[list->size];
    return 1;
}

int main(void) {
    int values[] = {10, 20, 30};
    IntList list = {values, 3, 3};     // borrows a stack array: do not free it
    int top;
    while (list_pop(&list, &top)) {
        printf("%d ", top);
    }
    printf("\n");
    return 0;
}
```

```text
30 20 10
```

`pop` only changes `size`; it does not free memory, and the list can reuse the slot on the next push.

**Exercise 4.** Each call to `make_label` returns a new block that is printed and then never freed, so three blocks leak. Free after use:

```c
#include <stdio.h>
#include <stdlib.h>

char *make_label(int n) {
    char *buf = malloc(16);
    if (buf == NULL) {
        return NULL;
    }
    snprintf(buf, 16, "item-%d", n);
    return buf;
}

int main(void) {
    for (int i = 0; i < 3; i++) {
        char *label = make_label(i);
        if (label == NULL) {
            return 1;
        }
        printf("%s\n", label);
        free(label);
    }
    return 0;
}
```

```text
item-0
item-1
item-2
```

The original also did not check for `NULL` from `malloc`.
