## Learning objectives

By the end of this lesson you will be able to:

- use `strlen`, `strcmp`, `strchr` and `strstr`,
- explain why `strcpy` and `strcat` are dangerous,
- copy and join strings safely with `snprintf` and length checks,
- describe how a buffer overflow happens and how to prevent it.

## The string library

`<string.h>` provides the standard functions.

| Function | What it does |
|----------|--------------|
| `strlen(s)` | number of characters before the terminator |
| `strcmp(a, b)` | 0 if equal, negative if `a` sorts before `b`, positive if after |
| `strncmp(a, b, n)` | compares at most `n` characters |
| `strchr(s, c)` | pointer to the first `c` in `s`, or `NULL` |
| `strstr(s, sub)` | pointer to the first `sub` in `s`, or `NULL` |
| `strcpy`, `strcat` | copy and append, **with no size check** |
| `memcpy`, `memset` | copy or fill raw bytes |

## Comparing and searching

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    const char *a = "apple";
    const char *b = "banana";

    printf("equal: %d\n", strcmp(a, "apple") == 0);
    printf("apple before banana: %d\n", strcmp(a, b) < 0);

    const char *sentence = "the quick brown fox";
    const char *hit = strstr(sentence, "quick");
    if (hit != NULL) {
        printf("found at position %td\n", hit - sentence);
    }
    const char *comma = strchr(sentence, ',');
    printf("comma found: %s\n", comma != NULL ? "yes" : "no");
    return 0;
}
```

```text
equal: 1
apple before banana: 1
found at position 4
comma found: no
```

Test the sign of `strcmp`, not an exact value: the standard only promises negative, zero or positive.

## Why strcpy and strcat are dangerous

They copy until they find a terminator and **never check** whether the destination is big enough. When the source is longer than the destination, the extra bytes overwrite whatever is next to the array in memory. This is a **buffer overflow**, one of the most common causes of security vulnerabilities in C programs.

```c
char name[8];
strcpy(name, "Programming");     // WRONG: 12 bytes into an 8-byte array
```

The program may crash, silently corrupt other variables or, in the worst case, let an attacker choose what runs next. Do not write this, and do not "fix" it by making the buffer larger than you think any input could be: check the length.

## Safe copying with snprintf

`snprintf(dest, size, format, ...)` never writes more than `size` bytes, always terminates the result (when `size` is greater than 0) and returns the length it *would have* produced. That lets you detect truncation.

```c
#include <stdio.h>

static void store_label(const char *source) {
    char dest[8];
    int needed = snprintf(dest, sizeof dest, "%s", source);

    printf("%s (needed %d)\n", dest, needed);
    if (needed >= (int)sizeof dest) {
        printf("The text was truncated.\n");
    }
}

int main(void) {
    store_label("Programming");
    return 0;
}
```

```text
Program (needed 11)
The text was truncated.
```

The text reaches `snprintf` through a function parameter on purpose. If you write the literal `"Programming"` directly in the `snprintf` call, GCC can see at compile time that it will not fit and warns with `-Wformat-truncation`; with optimisation turned on (`-O2`) it may warn here too. Such a warning is the compiler doing its job: in real code, fix the buffer size or handle the truncation.

## Joining strings safely

Check the space first, then append:

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    char path[32] = "reports/";
    const char *file = "march.txt";

    if (strlen(path) + strlen(file) + 1 <= sizeof path) {
        strcat(path, file);
        printf("%s\n", path);
    } else {
        printf("Too long\n");
    }
    return 0;
}
```

```text
reports/march.txt
```

The `+ 1` accounts for the terminator. Another way is `snprintf(path, sizeof path, "%s%s", "reports/", file)`, which does the check for you.

## Why not strncpy

`strncpy` looks like the safe version but does **not** add a terminator when the source is as long as or longer than the limit, and it pads short strings with zeros. It is easy to misuse. In this course use `snprintf`, or `memcpy` after you have checked the length.

## Common mistakes

- **Trusting the length of input.** Always measure before copying.
- **Using `sizeof` on a `char *` parameter.** It gives the pointer size. Pass the buffer size as an argument.
- **Printing a string that has no terminator.**
- **Comparing with `==` or `<`** instead of `strcmp`.

## Key points

- Compare with `strcmp`, search with `strchr` and `strstr`.
- `strcpy` and `strcat` do not check sizes; prefer `snprintf` or check lengths first.
- A buffer overflow writes past the end of an array and is undefined behaviour.
