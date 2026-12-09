## Learning objectives

By the end of this lesson you will be able to:

- open, check and close a file with `fopen` and `fclose`,
- write text with `fprintf` and read it back with `fgets`,
- choose the right file mode,
- report file errors with `perror`.

## Files and streams

Programs read and write files through a `FILE *`, a handle for a **stream** of bytes. The standard streams exist already: `stdin`, `stdout` and `stderr`. The file functions are in `<stdio.h>`.

![The steps of working with a file: open, check, read or write, close](../../files/img/file-io.png)

## Opening a file

`fopen(path, mode)` returns a `FILE *`, or `NULL` if it fails (the file is missing, the folder does not exist, no permission). **Always check.**

| Mode | Meaning |
|------|---------|
| `"r"` | read an existing file |
| `"w"` | write; creates the file or **erases** it if it exists |
| `"a"` | append to the end; creates it if needed |
| `"r+"` | read and write an existing file |
| add `b` (`"rb"`, `"wb"`) | binary mode (next lesson) |

## Writing text

```c
#include <stdio.h>

int main(void) {
    FILE *f = fopen("scores.txt", "w");
    if (f == NULL) {
        perror("Cannot open scores.txt");
        return 1;
    }
    fprintf(f, "Asha 88\n");
    fprintf(f, "Ravi 72\n");
    fprintf(f, "Meera 95\n");

    if (fclose(f) != 0) {
        perror("Error closing scores.txt");
        return 1;
    }
    printf("Saved 3 scores\n");
    return 0;
}
```

```text
Saved 3 scores
```

`fprintf` works like `printf` but takes the file as its first argument. `perror` prints your message followed by the system's reason, for example `Cannot open scores.txt: Permission denied`. Closing matters: `fclose` flushes buffered data to disk, and its result tells you if the final write failed.

## Reading text line by line

`fgets(buffer, size, file)` returns `NULL` at the end of the file or on error, so use it as the loop condition.

```c
#include <stdio.h>

int main(void) {
    FILE *f = fopen("scores.txt", "r");
    if (f == NULL) {
        perror("Cannot open scores.txt");
        return 1;
    }

    char line[64];
    int number = 1;
    while (fgets(line, sizeof line, f) != NULL) {
        printf("%d: %s", number, line);     // line already ends with \n
        number++;
    }
    fclose(f);
    return 0;
}
```

If `scores.txt` was created by the previous program, the output is:

```text
1: Asha 88
2: Ravi 72
3: Meera 95
```

A line longer than the buffer is returned in pieces, so for untrusted data check whether the last character is `'\n'`.

## Reading values with fscanf

`fscanf` parses values. Check its return value, which is the number of items matched.

```c
#include <stdio.h>

int main(void) {
    FILE *f = fopen("scores.txt", "r");
    if (f == NULL) {
        perror("Cannot open scores.txt");
        return 1;
    }

    char name[32];
    int score;
    int total = 0, count = 0;
    while (fscanf(f, "%31s %d", name, &score) == 2) {
        total += score;
        count++;
    }
    fclose(f);

    if (count > 0) {
        printf("%d scores, average %.1f\n", count, (double)total / count);
    }
    return 0;
}
```

```text
3 scores, average 85.0
```

Note the width `%31s`, which keeps a long name from overflowing `name`.

## Do not use feof as the loop condition

`while (!feof(f))` runs one time too many, because `feof` becomes true only *after* a read has failed. Test the return value of the read function instead, as above.

## Common mistakes

- **Not checking `fopen`.** Using a `NULL` stream crashes.
- **Opening with `"w"` when you meant `"a"`**, which erases the file.
- **Forgetting `fclose`.** Data may stay in memory and be lost, and the program leaks file handles.
- **Relative paths.** `"scores.txt"` is relative to the folder the program is *run from*, not the folder of the source file.
- **Using `%s` without a width** in `fscanf`.

## Key points

- Check `fopen`; close with `fclose` and check that too.
- Use `fgets` or `fscanf` and test their return values to stop at the end of the file.
- Report errors with `perror` or `strerror`.
