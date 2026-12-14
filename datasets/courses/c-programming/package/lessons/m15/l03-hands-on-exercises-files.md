## Exercises

### Exercise 1: write and read lines
Write the numbers 1 to 5, one per line, to `numbers.txt`, then read the file and print their sum.

### Exercise 2: append a log line
Write a program that appends the line `Program started` to `log.txt` every time it runs.

### Exercise 3: count lines and characters
Count the lines and characters of `numbers.txt`.

### Exercise 4: missing file
Open a file that does not exist and report the problem with `perror`.

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

int main(void) {
    FILE *f = fopen("numbers.txt", "w");
    if (f == NULL) {
        perror("numbers.txt");
        return 1;
    }
    for (int i = 1; i <= 5; i++) {
        fprintf(f, "%d\n", i);
    }
    fclose(f);

    f = fopen("numbers.txt", "r");
    if (f == NULL) {
        perror("numbers.txt");
        return 1;
    }
    int value, sum = 0;
    while (fscanf(f, "%d", &value) == 1) {
        sum += value;
    }
    fclose(f);
    printf("Sum: %d\n", sum);
    return 0;
}
```

```text
Sum: 15
```

**Exercise 2.**

```c
#include <stdio.h>

int main(void) {
    FILE *f = fopen("log.txt", "a");
    if (f == NULL) {
        perror("log.txt");
        return 1;
    }
    fprintf(f, "Program started\n");
    if (fclose(f) != 0) {
        perror("log.txt");
        return 1;
    }
    printf("Logged\n");
    return 0;
}
```

```text
Logged
```

Each run adds one more line, because mode `"a"` appends.

**Exercise 3.**

```c
#include <stdio.h>

int main(void) {
    FILE *f = fopen("numbers.txt", "r");
    if (f == NULL) {
        perror("numbers.txt");
        return 1;
    }
    int ch, lines = 0, chars = 0;
    while ((ch = fgetc(f)) != EOF) {
        chars++;
        if (ch == '\n') {
            lines++;
        }
    }
    fclose(f);
    printf("%d lines, %d characters\n", lines, chars);
    return 0;
}
```

For the five-line file from exercise 1:

```text
5 lines, 10 characters
```

`fgetc` returns an `int`, not a `char`, so that `EOF` can be told apart from every real character.

**Exercise 4.**

```c
#include <stdio.h>

int main(void) {
    FILE *f = fopen("does-not-exist.txt", "r");
    if (f == NULL) {
        perror("does-not-exist.txt");
        return 1;
    }
    fclose(f);
    return 0;
}
```

```text
does-not-exist.txt: No such file or directory
```

The text after the colon comes from the operating system and may differ between systems. `perror` writes to the error stream.
