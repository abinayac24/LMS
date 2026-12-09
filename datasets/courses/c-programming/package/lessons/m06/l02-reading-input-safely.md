## Learning objectives

By the end of this lesson you will be able to:

- read numbers with `scanf` and check that it succeeded,
- read a whole line safely with `fgets`,
- remove the trailing newline,
- convert text to a number with validation using `strtol`.

## Reading numbers with scanf

`scanf` reads formatted input. It needs the **address** of the variable, written with `&`, because it must store the value there. It returns the number of items it successfully read, and you must check that.

```c
#include <stdio.h>

int main(void) {
    int age;
    printf("Enter your age: ");
    if (scanf("%d", &age) != 1) {
        printf("That was not a number.\n");
        return 1;
    }
    printf("Next year you will be %d.\n", age + 1);
    return 0;
}
```

If the user types `19`:

```text
Enter your age: 19
Next year you will be 20.
```

If the user types `abc`, `scanf` returns `0`, the program prints `That was not a number.` and ends. Without the check, `age` would stay uninitialised.

For `double` use `%lf` with `scanf` (not `%f`). For a single character use `" %c"` with a leading space, which skips the new line left by earlier input.

## The danger of scanf with %s

`scanf("%s", name)` stops only at white space. If the user types more characters than `name` can hold, the extra characters overwrite other memory. This is a **buffer overflow** (module 11). If you must use `%s`, give a width one smaller than the array:

```c
char name[20];
scanf("%19s", name);    // at most 19 characters plus the terminating zero
```

It also stops at the first space, so `Asha Verma` would read only `Asha`.

## Reading a line with fgets

`fgets(buffer, size, stream)` reads at most `size - 1` characters, always adds the terminating zero, and keeps the newline if there was room. It is the safe way to read text.

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    char name[40];
    printf("Your full name: ");
    if (fgets(name, sizeof name, stdin) == NULL) {
        printf("No input.\n");
        return 1;
    }
    name[strcspn(name, "\n")] = '\0';    // remove the newline, if present
    printf("Hello, %s!\n", name);
    return 0;
}
```

If the user types `Asha Verma`:

```text
Your full name: Asha Verma
Hello, Asha Verma!
```

`strcspn(name, "\n")` returns the position of the first newline, or the length of the string if there is none, so the assignment is correct in both cases.

## Converting text to numbers safely

A robust approach reads a line with `fgets` and converts it with `strtol`, which reports where parsing stopped.

```c
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    char line[32];
    printf("Enter a whole number: ");
    if (fgets(line, sizeof line, stdin) == NULL) {
        return 1;
    }

    char *end;
    errno = 0;
    long value = strtol(line, &end, 10);
    if (end == line || errno != 0 || (*end != '\n' && *end != '\0')) {
        printf("Invalid number.\n");
        return 1;
    }
    printf("Double is %ld\n", value * 2);
    return 0;
}
```

Input `21` gives `Double is 42`; input `21x` gives `Invalid number.`.

## Mixing scanf and fgets

`scanf("%d", &n)` leaves the newline in the input. A following `fgets` then reads an empty line. Prefer one style: read every line with `fgets` and convert it yourself.

## Common mistakes

- **Forgetting `&`** in `scanf("%d", age)`. It stores into a random address.
- **Not checking the return value** of `scanf`.
- **Using `gets`.** It cannot limit input and was removed from the language in C11. Never use it.
- **Leaving the newline in the string** after `fgets`, which then prints an extra blank line or breaks comparisons.

## Key points

- Check what `scanf` returns, and give `%s` a width.
- `fgets` plus `strcspn` reads a line safely.
- `strtol` converts text to a number and tells you whether the whole text was valid.
