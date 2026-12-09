"""C Programming, modules 11 to 13."""


def L(title: str, minutes: int, body: str) -> dict:
    return {"title": title, "minutes": minutes, "body": body}


M11_L1 = r'''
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
'''

M11_L2 = r'''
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
'''

M11_EX = r'''
## Exercises

### Exercise 1: reverse a string
Reverse a string in place and print it.

### Exercise 2: palindrome
Check whether a word is a palindrome, ignoring case.

### Exercise 3: count words
Count the words in a sentence, where words are separated by one or more spaces.

### Exercise 4: safe join
Build `"<first> <last>"` in a 16-byte buffer with `snprintf` and report truncation.

### Exercise 5: replace a character
Replace every `-` in `"2026-12-04"` with `/`.

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    char s[] = "stressed";
    size_t n = strlen(s);
    for (size_t i = 0; i < n / 2; i++) {
        char tmp = s[i];
        s[i] = s[n - 1 - i];
        s[n - 1 - i] = tmp;
    }
    printf("%s\n", s);
    return 0;
}
```

```text
desserts
```

**Exercise 2.**

```c
#include <ctype.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    const char *word = "Level";
    size_t n = strlen(word);
    int ok = 1;
    for (size_t i = 0; i < n / 2; i++) {
        if (tolower((unsigned char)word[i]) != tolower((unsigned char)word[n - 1 - i])) {
            ok = 0;
            break;
        }
    }
    printf("%s is %sa palindrome\n", word, ok ? "" : "not ");
    return 0;
}
```

```text
Level is a palindrome
```

**Exercise 3.** Count the places where a non-space follows a space (or the start):

```c
#include <ctype.h>
#include <stdio.h>

int main(void) {
    const char *s = "  C is   a small language ";
    int words = 0;
    int in_word = 0;
    for (size_t i = 0; s[i] != '\0'; i++) {
        if (isspace((unsigned char)s[i])) {
            in_word = 0;
        } else if (!in_word) {
            in_word = 1;
            words++;
        }
    }
    printf("%d words\n", words);
    return 0;
}
```

```text
5 words
```

**Exercise 4.**

```c
#include <stdio.h>

static void build_full_name(const char *first, const char *last) {
    char full[16];
    int needed = snprintf(full, sizeof full, "%s %s", first, last);
    printf("%s\n", full);
    if (needed >= (int)sizeof full) {
        printf("truncated, needed %d bytes\n", needed + 1);
    }
}

int main(void) {
    build_full_name("Alexandria", "Fernandes");
    return 0;
}
```

```text
Alexandria Fern
truncated, needed 21 bytes
```

The full text has 20 characters, so 21 bytes with the terminator. The buffer keeps the first 15 characters plus the terminator.

**Exercise 5.**

```c
#include <stdio.h>

int main(void) {
    char date[] = "2026-12-04";
    for (size_t i = 0; date[i] != '\0'; i++) {
        if (date[i] == '-') {
            date[i] = '/';
        }
    }
    printf("%s\n", date);
    return 0;
}
```

```text
2026/12/04
```
'''

M11_QZ = r'''
## Questions

1. What is the null terminator and why does every string need one?
2. How many bytes does `char s[] = "Hi";` occupy?
3. Why is `if (a == b)` wrong to compare two strings?
4. What is a buffer overflow?
5. Why is `strcpy(dest, src)` unsafe, and what do you use instead in this course?
6. Why is modifying a string literal a mistake?

## Answers

1. It is the character `'\0'` (value 0). String functions read until they find it; without it they read past the end.
2. Three: `H`, `i` and the terminator.
3. It compares the addresses of the arrays, not their contents. Use `strcmp(a, b) == 0`.
4. Writing more data into an array than it can hold, which overwrites neighbouring memory. It is undefined behaviour and a common security flaw.
5. It does not check the size of the destination. Use `snprintf`, or check lengths first.
6. Literals are stored in read-only memory, so writing to one is undefined behaviour and usually crashes.
'''

M12_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- explain what a memory address is,
- declare a pointer, take an address with `&` and follow it with `*`,
- use `NULL` and check a pointer before using it,
- name the three classic pointer errors.

## Variables live at addresses

Every variable occupies bytes in memory, and each byte has a numeric **address**. A **pointer** is a variable whose value is the address of another variable.

![A pointer variable holding the address of an int variable](../../files/img/pointer-memory.png)

| Syntax | Meaning |
|--------|---------|
| `int *p;` | `p` is a pointer to an `int` |
| `&age` | the address of `age` |
| `*p` | the variable `p` points to (**dereferencing**) |

```c
#include <stdio.h>

int main(void) {
    int age = 25;
    int *p = &age;

    printf("age = %d, *p = %d\n", age, *p);

    *p = 26;                              // changes age through the pointer
    printf("age is now %d\n", age);
    printf("p points to age: %d\n", p == &age);
    return 0;
}
```

```text
age = 25, *p = 25
age is now 26
p points to age: 1
```

`*p = 26;` writes to the memory `p` points at, which is `age`. Printing the address itself needs `%p` with a `void *` cast and gives a different value on each system and often on each run:

```c
printf("address of age: %p\n", (void *)&age);
```

## The type matters

A pointer's type tells the compiler how many bytes to read and how to interpret them. An `int *` reads an `int`; a `double *` reads a `double`. The pointers themselves are all the same size, typically 8 bytes on a 64-bit system:

```c
#include <stdio.h>

int main(void) {
    printf("%zu %zu\n", sizeof(int *), sizeof(double *));
    return 0;
}
```

```text
8 8
```

## NULL

`NULL` is a pointer value that points to nothing. Use it for "no object yet", and test before dereferencing:

```c
#include <stdio.h>

int main(void) {
    int *p = NULL;

    if (p == NULL) {
        printf("p points to nothing\n");
    } else {
        printf("value: %d\n", *p);
    }
    return 0;
}
```

```text
p points to nothing
```

Dereferencing `NULL` is undefined behaviour and normally terminates the program with a "segmentation fault".

## The three classic pointer errors

| Error | Example | What goes wrong |
|-------|---------|-----------------|
| Uninitialised pointer | `int *p; *p = 5;` | `p` holds garbage, so the write goes to a random address |
| Null pointer dereference | `int *p = NULL; *p = 5;` | writing to address zero crashes |
| Dangling pointer | pointer to a variable that no longer exists | reads or writes memory that now belongs to something else |

Defend against them: initialise every pointer (to an address or to `NULL`), test for `NULL` before use, and never keep a pointer to something whose lifetime has ended.

## const and pointers

```c
const int *p;       // can change where p points, cannot change the int through p
int *const q = &x;  // q always points to x, but the int can change
```

Read the declaration from right to left: `const int *p` is "p is a pointer to an int that is const".

## Common mistakes

- **Mixing up `*` in a declaration and `*` in an expression.** In `int *p` it means "pointer to"; in `*p = 3` it means "the thing p points to".
- **Writing `int *a, b;`**, which declares one pointer and one plain `int`.
- **Using a pointer after the object is gone.**
- **Printing a pointer with `%d`.** Use `%p` and cast to `void *`.

## Key points

- `&x` gives an address; `*p` follows a pointer.
- Initialise pointers, and check for `NULL` before dereferencing.
- Uninitialised, null and dangling pointers are the three errors to avoid.
'''

M12_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- change a caller's variable by passing its address,
- return several results through pointer parameters,
- use `const` pointer parameters for read-only data,
- explain why returning a pointer to a local variable is a bug.

## Pass by pointer

Arguments are copied (module 9), so a function cannot change the caller's variable. Pass a **pointer** instead: the pointer is copied, but it still points at the caller's variable.

```c
#include <stdio.h>

void swap(int *a, int *b) {
    int tmp = *a;
    *a = *b;
    *b = tmp;
}

int main(void) {
    int x = 3, y = 8;
    swap(&x, &y);
    printf("x=%d y=%d\n", x, y);
    return 0;
}
```

```text
x=8 y=3
```

This is exactly why `scanf` needs `&age`.

## Returning more than one value

A function returns one value, but pointer parameters can carry extra results out:

```c
#include <stdio.h>

int min_max(const int values[], size_t n, int *min_out, int *max_out) {
    if (n == 0 || min_out == NULL || max_out == NULL) {
        return 0;                       // failure
    }
    *min_out = values[0];
    *max_out = values[0];
    for (size_t i = 1; i < n; i++) {
        if (values[i] < *min_out) {
            *min_out = values[i];
        }
        if (values[i] > *max_out) {
            *max_out = values[i];
        }
    }
    return 1;                           // success
}

int main(void) {
    int data[] = {8, 3, 15, 6};
    int lo, hi;
    if (min_max(data, 4, &lo, &hi)) {
        printf("min %d, max %d\n", lo, hi);
    }
    return 0;
}
```

```text
min 3, max 15
```

The return value reports success and the pointers deliver the data. Validating the pointers first protects against a caller that passes `NULL`.

## const pointer parameters

A parameter such as `const int values[]` or `const char *text` promises that the function will not change the data. The compiler enforces it, and callers can see at a glance which functions only read.

```c
#include <stdio.h>

size_t count_char(const char *text, char target) {
    size_t count = 0;
    for (size_t i = 0; text[i] != '\0'; i++) {
        if (text[i] == target) {
            count++;
        }
    }
    return count;
}

int main(void) {
    printf("%zu\n", count_char("banana", 'a'));
    return 0;
}
```

```text
3
```

## Never return the address of a local variable

Local variables live in the function's stack frame, which is released when the function returns.

```c
int *make_number(void) {
    int n = 42;
    return &n;          // WRONG: n no longer exists after the return
}
```

The caller receives a **dangling pointer**. Using it is undefined behaviour: it might still show 42 for a while and then change. GCC warns with `-Wall`. Three correct ways to get data out of a function:

1. return the value itself,
2. fill a variable that the caller provides, through a pointer parameter,
3. allocate memory with `malloc` and document that the caller must `free` it (module 14).

## Pointers to pointers (a first look)

When a function must change a *pointer* of the caller, such as making it point to newly allocated memory, it needs a pointer to that pointer, written `int **`. You will use this form in module 14. For now remember: to change the caller's `T`, pass `T *`; to change the caller's `T *`, pass `T **`.

## Common mistakes

- **Passing `x` instead of `&x`**, or the reverse. The compiler warns about the mismatch.
- **Forgetting `*` when changing the value**: `a = 5` inside `swap` would change the local pointer only.
- **Not checking pointer parameters for `NULL`** in a function that is part of a public interface.
- **Returning the address of a local variable.**

## Key points

- To let a function change a variable, pass its address.
- Output parameters return extra results; `const` marks read-only inputs.
- A pointer to a local variable is invalid once the function returns.
'''

M12_L3 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- explain the relationship between arrays and pointers,
- use pointer arithmetic to step through an array,
- subtract pointers and stay inside the valid range,
- rewrite common string functions with pointers.

## An array name is the address of its first element

In most expressions the name of an array **decays** to a pointer to its first element. Therefore `a[i]` means exactly `*(a + i)`.

```c
#include <stdio.h>

int main(void) {
    int a[] = {10, 20, 30, 40};
    int *p = a;                       // same as &a[0]

    printf("%d %d %d\n", *p, *(p + 1), p[2]);
    printf("a[3] = %d, *(a + 3) = %d\n", a[3], *(a + 3));
    return 0;
}
```

```text
10 20 30
a[3] = 40, *(a + 3) = 40
```

An array is **not** a pointer. `sizeof a` is the whole array (16 bytes here) whereas `sizeof p` is the size of one pointer. The two are interchangeable in most calls, which is why an array parameter is really a pointer.

## Pointer arithmetic

Adding `n` to a pointer moves it by `n` **elements**, not by `n` bytes. For an `int *`, `p + 1` is the address four bytes further on (when `int` is four bytes). The compiler multiplies by the element size for you.

```c
#include <stdio.h>

int main(void) {
    double prices[] = {1.5, 2.5, 3.5, 4.5};
    double total = 0.0;

    for (const double *p = prices; p < prices + 4; p++) {
        total += *p;
    }
    printf("Total: %.1f\n", total);
    return 0;
}
```

```text
Total: 12.0
```

`prices + 4` is one position past the last element. The standard allows you to compute and compare that address but **not to dereference it**.

## Valid pointer arithmetic

| Operation | Allowed when |
|-----------|--------------|
| `p + n`, `p - n` | the result stays inside the array or exactly one past its end |
| `p - q` | both point into the same array; the result has type `ptrdiff_t` |
| `p < q`, `p == q` | both point into the same array |
| `*p` | `p` points at a real element (not one past the end, not `NULL`) |

Anything else is undefined behaviour, even if it appears to work.

```c
#include <stdio.h>

int main(void) {
    int a[] = {5, 10, 15, 20, 25};
    int *first = &a[1];
    int *last = &a[4];

    printf("elements between: %td\n", last - first);
    printf("last is after first: %d\n", last > first);
    return 0;
}
```

```text
elements between: 3
last is after first: 1
```

## Strings and pointers

Because strings are `char` arrays, pointers walk them naturally. Here is `strlen` written with a pointer:

```c
#include <stdio.h>

size_t my_strlen(const char *s) {
    const char *p = s;
    while (*p != '\0') {
        p++;
    }
    return (size_t)(p - s);
}

int main(void) {
    printf("%zu\n", my_strlen("pointer"));
    return 0;
}
```

```text
7
```

And a copy that respects the destination size:

```c
#include <stdio.h>

size_t copy_text(char *dest, size_t dest_size, const char *src) {
    size_t i = 0;
    if (dest_size == 0) {
        return 0;
    }
    while (i + 1 < dest_size && src[i] != '\0') {
        dest[i] = src[i];
        i++;
    }
    dest[i] = '\0';
    return i;
}

int main(void) {
    char small[6];
    size_t n = copy_text(small, sizeof small, "pointers");
    printf("%s (%zu copied)\n", small, n);
    return 0;
}
```

```text
point (5 copied)
```

## Arrays of pointers

An array can hold pointers. This is how a list of strings is stored:

```c
#include <stdio.h>

int main(void) {
    const char *days[] = {"Mon", "Tue", "Wed"};
    for (int i = 0; i < 3; i++) {
        printf("%s\n", days[i]);
    }
    return 0;
}
```

```text
Mon
Tue
Wed
```

## Common mistakes

- **Walking past the end** of an array with a pointer.
- **Thinking `p + 1` adds one byte.** It adds one element.
- **Using `sizeof` on a pointer** that came from an array parameter.
- **Comparing or subtracting pointers** that belong to different arrays.
- **Dereferencing the one-past-the-end pointer.**

## Key points

- `a[i]` is `*(a + i)`; an array name decays to a pointer to its first element.
- Pointer arithmetic moves in whole elements and must stay within the array, or one past its end.
- Pointers are the natural way to step through strings.
'''

M12_EX = r'''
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
'''

M12_QZ = r'''
## Questions

1. What do `&x` and `*p` mean?
2. What is stored in a pointer?
3. Why does `swap(int *a, int *b)` work when `swap(int a, int b)` does not?
4. What does `p + 1` do when `p` is an `int *`?
5. Name the three classic pointer errors.
6. Why is returning `&local_variable` wrong?

## Answers

1. `&x` is the address of `x`; `*p` is the object `p` points to.
2. The address of another object (or `NULL`).
3. The pointers let the function reach the caller's variables; with plain `int` parameters it would only swap copies.
4. It yields the address of the next `int`, that is, `sizeof(int)` bytes further on.
5. An uninitialised pointer, a null pointer dereference and a dangling pointer.
6. The local variable stops existing when the function returns, so the pointer refers to memory that is no longer valid.
'''

M13_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- define a `struct` and create variables of that type,
- access members with `.` and `->`,
- build arrays of structures and nested structures,
- pass structures to functions efficiently.

## Grouping related data

An array holds many values of **one** type. A **structure** groups values of **different** types that describe one thing, such as a student.

![A struct Student made of three members stored one after another](../../files/img/struct-layout.png)

```c
#include <stdio.h>

struct Student {
    char name[20];
    int roll;
    double gpa;
};

int main(void) {
    struct Student s = {"Asha", 12, 8.7};

    printf("%s (roll %d) has GPA %.1f\n", s.name, s.roll, s.gpa);

    s.gpa = 9.1;
    printf("Updated GPA: %.1f\n", s.gpa);
    return 0;
}
```

```text
Asha (roll 12) has GPA 8.7
Updated GPA: 9.1
```

`struct Student` is a new type. Members are reached with the **dot operator**. Because `name` is an array, assign to it with `snprintf` or `strcpy` after checking the length, not with `=`.

## Designated initialisers

C99 lets you name the members, which is clearer and safe if the order changes. Members you leave out are zero.

```c
struct Student t = {.roll = 7, .name = "Ravi"};
```

## Pointers to structures: the arrow operator

With a pointer, use `->`. `p->roll` means `(*p).roll`.

```c
#include <stdio.h>

struct Student {
    char name[20];
    int roll;
    double gpa;
};

void add_bonus(struct Student *s, double bonus) {
    s->gpa += bonus;
}

void print_student(const struct Student *s) {
    printf("%-6s roll %2d GPA %.1f\n", s->name, s->roll, s->gpa);
}

int main(void) {
    struct Student s = {"Meera", 3, 7.5};
    add_bonus(&s, 0.4);
    print_student(&s);
    return 0;
}
```

```text
Meera  roll  3 GPA 7.9
```

Passing a structure **by value** copies every member. For anything larger than a few bytes pass a pointer, and use `const` when the function only reads.

## Arrays of structures

```c
#include <stdio.h>

struct Student {
    char name[20];
    int roll;
    double gpa;
};

int main(void) {
    struct Student class_list[] = {
        {"Asha", 1, 8.7},
        {"Ravi", 2, 7.2},
        {"Meera", 3, 9.1}
    };
    size_t n = sizeof class_list / sizeof class_list[0];
    double best = 0.0;
    size_t best_index = 0;

    for (size_t i = 0; i < n; i++) {
        if (class_list[i].gpa > best) {
            best = class_list[i].gpa;
            best_index = i;
        }
    }
    printf("Top student: %s (%.1f)\n", class_list[best_index].name, best);
    return 0;
}
```

```text
Top student: Meera (9.1)
```

## Nested structures

```c
struct Date {
    int day, month, year;
};

struct Enrolment {
    struct Student student;
    struct Date joined;
};
```

Access with chained dots: `e.joined.year`.

## Size and padding

The compiler may insert unused **padding bytes** between members so that each is properly aligned for the processor. Therefore `sizeof(struct Student)` can be larger than the sum of its members' sizes. Never assume a size or a layout: use `sizeof`, and never write a structure to a file or send it over a network as raw bytes unless you control both ends.

## Common mistakes

- **Forgetting the `struct` keyword** in the declaration `Student s;` (it works only after a `typedef`, next lesson).
- **Comparing structures with `==`.** It is not allowed; compare members.
- **Assigning a string to a `char` array member with `=`.**
- **Using `.` on a pointer or `->` on a value.**
- **Forgetting the semicolon** after the closing brace of the definition.

## Key points

- A structure groups different types under one name; use `.` on a value and `->` on a pointer.
- Pass large structures by pointer, with `const` if they are read-only.
- Padding means `sizeof` may exceed the sum of the members.
'''

M13_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- create readable type names with `typedef`,
- define and use enumerations,
- explain how a union shares memory between members,
- combine an enumeration and a union into a tagged union.

## typedef

`typedef` gives an existing type a new name. It removes the repeated `struct` keyword and makes intent clearer.

```c
#include <stdio.h>

typedef struct {
    double x;
    double y;
} Point;

double squared_distance(Point a, Point b) {
    double dx = a.x - b.x;
    double dy = a.y - b.y;
    return dx * dx + dy * dy;
}

int main(void) {
    Point p = {0.0, 0.0};
    Point q = {3.0, 4.0};
    printf("Squared distance: %.1f\n", squared_distance(p, q));
    return 0;
}
```

```text
Squared distance: 25.0
```

## Enumerations

An `enum` defines a set of named integer constants. The first is 0 unless you say otherwise.

```c
#include <stdio.h>

enum Status { PENDING, ACTIVE, CLOSED };

const char *status_name(enum Status s) {
    switch (s) {
    case PENDING:
        return "pending";
    case ACTIVE:
        return "active";
    case CLOSED:
        return "closed";
    }
    return "unknown";
}

int main(void) {
    enum Status s = ACTIVE;
    printf("Status: %s (value %d)\n", status_name(s), (int)s);
    return 0;
}
```

```text
Status: active (value 1)
```

Use an enumeration instead of "magic numbers" such as `2`: `CLOSED` explains itself and the compiler can warn when a `switch` forgets a case.

## Unions

A **union** stores its members in the **same** memory, so it holds one of them at a time. Its size is that of its largest member.

```c
#include <stdio.h>

union Number {
    int whole;
    double decimal;
};

int main(void) {
    union Number n;

    n.whole = 42;
    printf("whole: %d\n", n.whole);

    n.decimal = 2.5;               // overwrites the same memory
    printf("decimal: %.1f\n", n.decimal);

    printf("size: %zu\n", sizeof(union Number));
    return 0;
}
```

```text
whole: 42
decimal: 2.5
size: 8
```

The size is 8 on typical systems because `double` is the largest member. After the second assignment `n.whole` no longer holds 42; reading a member other than the one last written is unreliable, so a union needs a way to remember which member is valid.

## A tagged union

Pair a union with an enumeration called a **tag**:

```c
#include <stdio.h>

enum Kind { KIND_INT, KIND_DOUBLE };

struct Value {
    enum Kind kind;
    union {
        int whole;
        double decimal;
    } data;
};

void print_value(const struct Value *v) {
    if (v->kind == KIND_INT) {
        printf("int %d\n", v->data.whole);
    } else {
        printf("double %.2f\n", v->data.decimal);
    }
}

int main(void) {
    struct Value a = {KIND_INT, {.whole = 7}};
    struct Value b = {KIND_DOUBLE, {.decimal = 3.14159}};
    print_value(&a);
    print_value(&b);
    return 0;
}
```

```text
int 7
double 3.14
```

This is the standard way to store "one of several kinds of value", for example in an interpreter or a message format.

## Common mistakes

- **Reading a union member other than the one last written** without a tag to tell which is valid.
- **Assuming enum values are always consecutive or that an `enum` variable only holds listed values.** C does not stop you assigning other integers.
- **Forgetting `typedef` makes a name, not a new type**; it creates no new storage.
- **Duplicate enumerator names**, which clash in the same scope.

## Key points

- `typedef` names a type; `enum` names a set of integer constants.
- A union overlays its members in one block of memory.
- Use a tag with a union so you always know which member is valid.
'''

M13_EX = r'''
## Exercises

### Exercise 1: a book record
Define `struct Book` with title (`char[30]`), pages (`int`) and price (`double`). Create one with an initialiser and print it.

### Exercise 2: longest book
Create an array of three books and print the title of the one with most pages.

### Exercise 3: update through a pointer
Write `void apply_discount(struct Book *b, double percent)` and apply 10% to a book that costs 200.

### Exercise 4: typedef and enum
Define an enumeration `Weekday` (MON to SUN) and a function returning `1` for SAT and SUN.

### Exercise 5: tagged union
Store either an integer or a short string in a tagged union and print it.

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

struct Book {
    char title[30];
    int pages;
    double price;
};

int main(void) {
    struct Book b = {"C Basics", 320, 450.0};
    printf("%s, %d pages, %.2f\n", b.title, b.pages, b.price);
    return 0;
}
```

```text
C Basics, 320 pages, 450.00
```

**Exercise 2.**

```c
#include <stdio.h>

struct Book {
    char title[30];
    int pages;
    double price;
};

int main(void) {
    struct Book shelf[] = {
        {"Pointers", 210, 300.0},
        {"Algorithms", 540, 650.0},
        {"Debugging", 180, 250.0}
    };
    size_t longest = 0;
    for (size_t i = 1; i < 3; i++) {
        if (shelf[i].pages > shelf[longest].pages) {
            longest = i;
        }
    }
    printf("%s\n", shelf[longest].title);
    return 0;
}
```

```text
Algorithms
```

**Exercise 3.**

```c
#include <stdio.h>

struct Book {
    char title[30];
    int pages;
    double price;
};

void apply_discount(struct Book *b, double percent) {
    b->price -= b->price * percent / 100.0;
}

int main(void) {
    struct Book b = {"Notes", 100, 200.0};
    apply_discount(&b, 10.0);
    printf("%.2f\n", b.price);
    return 0;
}
```

```text
180.00
```

**Exercise 4.**

```c
#include <stdio.h>

typedef enum { MON, TUE, WED, THU, FRI, SAT, SUN } Weekday;

int is_weekend(Weekday d) {
    return d == SAT || d == SUN;
}

int main(void) {
    printf("%d %d\n", is_weekend(FRI), is_weekend(SUN));
    return 0;
}
```

```text
0 1
```

**Exercise 5.**

```c
#include <stdio.h>

enum Kind { IS_NUMBER, IS_TEXT };

struct Item {
    enum Kind kind;
    union {
        int number;
        char text[8];
    } u;
};

void show(const struct Item *it) {
    if (it->kind == IS_NUMBER) {
        printf("number %d\n", it->u.number);
    } else {
        printf("text %s\n", it->u.text);
    }
}

int main(void) {
    struct Item a = {IS_NUMBER, {.number = 99}};
    struct Item b = {IS_TEXT, {.text = "hello"}};
    show(&a);
    show(&b);
    return 0;
}
```

```text
number 99
text hello
```
'''

M13_QZ = r'''
## Questions

1. What is the difference between `.` and `->`?
2. Why can `sizeof(struct S)` be larger than the sum of its members?
3. Can you compare two structures with `==`?
4. What does a union do with its members' memory?
5. What does the "tag" in a tagged union do?
6. What value does the first enumerator get by default?

## Answers

1. `.` accesses a member of a structure value; `->` accesses a member through a pointer to a structure.
2. The compiler may add padding between members for alignment.
3. No. Compare member by member.
4. All members share the same memory, so only one holds a valid value at a time.
5. It records which member is currently valid.
6. 0.
'''

MODULES = [
    {
        "n": 11,
        "title": "Strings",
        "description": "Work with C strings as null-terminated character arrays, use the string library, and copy text without overflowing a buffer.",
        "learn": [L("C strings", 30, M11_L1), L("The string library and safe copying", 35, M11_L2)],
        "practice": L("Hands-on exercises: strings", 45, M11_EX),
        "check": L("Knowledge check: strings", 10, M11_QZ),
    },
    {
        "n": 12,
        "title": "Pointers",
        "description": "Understand addresses and pointers, pass variables by pointer, use pointer arithmetic, and avoid the classic pointer errors.",
        "learn": [
            L("Addresses and pointers", 35, M12_L1),
            L("Pointers and functions", 35, M12_L2),
            L("Pointer arithmetic, arrays and strings", 40, M12_L3),
        ],
        "practice": L("Hands-on exercises: pointers", 50, M12_EX),
        "check": L("Knowledge check: pointers", 10, M12_QZ),
    },
    {
        "n": 13,
        "title": "Structures and Unions",
        "description": "Group related data with structures, name types with typedef, and use enumerations and unions.",
        "learn": [L("Structures", 35, M13_L1), L("typedef, enumerations and unions", 35, M13_L2)],
        "practice": L("Hands-on exercises: structures and unions", 45, M13_EX),
        "check": L("Knowledge check: structures and unions", 10, M13_QZ),
    },
]
