## Exercises

### Exercise 1: read a pointer
Declare `int n = 40;` and a pointer to it. Use only the pointer to add 2 to `n` and print `n`.

### Exercise 2: divide with remainder
Write `void divide(int a, int b, int *quotient, int *remainder)` and test it with 17 and 5.

### Exercise 3: sum with a pointer
Sum an array of five integers using a pointer that walks from the first element to one past the last.

### Exercise 4: count vowels
Write `size_t count_vowels(const char *s)` using a pointer.

### Exercise 5: spot the bug
Explain what is wrong and fix it:

```c
char *greeting(void) {
    char text[] = "hello";
    return text;
}
```

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int main(void) {
    int n = 40;
    int *p = &n;
    *p += 2;
    printf("%d\n", n);
    return 0;
}
```

```text
42
```

**Exercise 2.**

```c
#include <stdio.h>

void divide(int a, int b, int *quotient, int *remainder) {
    *quotient = a / b;
    *remainder = a % b;
}

int main(void) {
    int q, r;
    divide(17, 5, &q, &r);
    printf("17 = 5 x %d + %d\n", q, r);
    return 0;
}
```

```text
17 = 5 x 3 + 2
```

The caller must make sure `b` is not zero before calling.

**Exercise 3.**

```c
#include <stdio.h>

int main(void) {
    int a[] = {4, 8, 15, 16, 23};
    int sum = 0;
    for (const int *p = a; p != a + 5; p++) {
        sum += *p;
    }
    printf("%d\n", sum);
    return 0;
}
```

```text
66
```

**Exercise 4.**

```c
#include <ctype.h>
#include <stdio.h>

size_t count_vowels(const char *s) {
    size_t count = 0;
    for (const char *p = s; *p != '\0'; p++) {
        switch (tolower((unsigned char)*p)) {
        case 'a':
        case 'e':
        case 'i':
        case 'o':
        case 'u':
            count++;
            break;
        default:
            break;
        }
    }
    return count;
}

int main(void) {
    printf("%zu\n", count_vowels("Pointers and Arrays"));
    return 0;
}
```

```text
6
```

**Exercise 5.** `text` is a local array, destroyed when `greeting` returns, so the caller gets a dangling pointer. Return a string literal instead (it lives for the whole run):

```c
const char *greeting(void) {
    return "hello";
}
```

Or let the caller supply the buffer, or allocate with `malloc` (module 14).
