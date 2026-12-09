## Exercises

### Exercise 1: introduce yourself
Write a program that prints your name on the first line and `C Programming` on the second line.

### Exercise 2: a message box
Print the following three lines exactly:

```text
+-----------+
| Learning C |
+-----------+
```

Then fix the frame so that the right edges line up.

### Exercise 3: predict the output
What does this program print?

```c
#include <stdio.h>

int main(void) {
    printf("One\tTwo\n");
    printf("Three\n\n");
    printf("Four");
    return 0;
}
```

### Exercise 4: find the mistakes
This program has three mistakes. Find them without compiling it first.

```c
#include <stdio.h>

int main(void) {
    printf("Hello")
    printf("World\n");
    retrun 0;
}
```

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int main(void) {
    printf("Asha Verma\n");
    printf("C Programming\n");
    return 0;
}
```

**Exercise 2.** The text line is one character wider than the borders. Make the borders one character longer (or remove a space):

```c
#include <stdio.h>

int main(void) {
    printf("+------------+\n");
    printf("| Learning C |\n");
    printf("+------------+\n");
    return 0;
}
```

**Exercise 3.** `\t` is a tab, so the first line is `One`, a tab, then `Two`. `Three` is followed by a blank line because of the two `\n`. The last `printf` has no `\n`, so the output ends without a new line:

```text
One	Two
Three

Four
```

**Exercise 4.** (1) The first `printf` is missing its semicolon. (2) `retrun` is a misspelling of `return`. (3) The two `printf` calls would print `HelloWorld` on one line because the first has no `\n`; this is a logic slip rather than an error, and you should decide whether it is what you want.
