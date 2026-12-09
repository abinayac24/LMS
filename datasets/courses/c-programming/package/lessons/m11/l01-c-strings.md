## Learning objectives

By the end of this lesson you will be able to:

- explain that a C string is an array of `char` ended by a zero byte,
- declare strings as arrays and as string literals,
- print, measure and walk through a string,
- explain why the array must always have room for the terminator.

## A string is an array of characters

C has no string type. A **string** is a sequence of `char` values followed by the **null terminator**, the character `'\0'` (value 0). Functions that take a string read until they find that zero.

![The string Hello stored as six bytes ending in a null terminator](../../files/img/string-memory.png)

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    char word[] = "Hello";

    printf("%s has %zu characters but occupies %zu bytes\n", word, strlen(word), sizeof word);
    return 0;
}
```

```text
Hello has 5 characters but occupies 6 bytes
```

`strlen` counts the characters before the terminator. `sizeof word` counts every byte of the array, including the terminator. The compiler sized the array from the literal, so `word` is exactly six `char` values.

## Ways to declare a string

```c
char a[] = "Hello";          // a modifiable array of 6 bytes
char b[20] = "Hello";        // room for up to 19 characters, rest zero
const char *c = "Hello";     // points to a string literal: read-only
```

A **string literal** is stored by the compiler in read-only memory. Writing to it, as in `c[0] = 'J';`, is undefined behaviour and usually crashes. That is why the pointer type should be `const char *`, so that the compiler stops you. If you need to change the text, copy it into an array like `a`.

## Walking through a string

Because the string ends with `'\0'`, you can loop until you reach it:

```c
#include <ctype.h>
#include <stdio.h>

int main(void) {
    char text[] = "Learn C in 2026";
    int letters = 0, digits = 0, spaces = 0;

    for (size_t i = 0; text[i] != '\0'; i++) {
        unsigned char ch = (unsigned char)text[i];
        if (isalpha(ch)) {
            letters++;
        } else if (isdigit(ch)) {
            digits++;
        } else if (isspace(ch)) {
            spaces++;
        }
    }
    printf("letters=%d digits=%d spaces=%d\n", letters, digits, spaces);
    return 0;
}
```

```text
letters=8 digits=4 spaces=3
```

The functions in `ctype.h` (`isalpha`, `isdigit`, `isspace`, `toupper`, `tolower`) expect a value that fits in `unsigned char`, so cast a plain `char` before passing it.

Changing case in place:

```c
#include <ctype.h>
#include <stdio.h>

int main(void) {
    char name[] = "asha verma";
    for (size_t i = 0; name[i] != '\0'; i++) {
        name[i] = (char)toupper((unsigned char)name[i]);
    }
    printf("%s\n", name);
    return 0;
}
```

```text
ASHA VERMA
```

## The terminator is not optional

```c
char bad[5] = {'H', 'e', 'l', 'l', 'o'};   // no room for '\0'
printf("%s\n", bad);                       // WRONG: reads past the array
```

`printf` keeps reading until it happens to find a zero byte somewhere in memory, which is undefined behaviour. An array that will hold a string of `n` characters must have `n + 1` elements.

## Common mistakes

- **Comparing strings with `==`.** It compares addresses. Use `strcmp` (next lesson).
- **Assigning with `=`.** `a = "Bye";` is not allowed for an array. Copy the characters.
- **Modifying a string literal.**
- **Forgetting the extra byte** for the terminator when sizing a buffer.
- **Confusing `'A'` (a character) with `"A"` (a two-byte string).**

## Key points

- A string is a `char` array ended by `'\0'`.
- `strlen` excludes the terminator; `sizeof` of an array includes it.
- String literals are read-only; use `const char *` for them and an array when you need to change the text.
