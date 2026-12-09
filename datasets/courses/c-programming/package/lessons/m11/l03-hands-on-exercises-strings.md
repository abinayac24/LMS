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
