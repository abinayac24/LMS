"""C Programming, modules 14 to 17."""


def L(title: str, minutes: int, body: str) -> dict:
    return {"title": title, "minutes": minutes, "body": body}


M14_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- describe the stack and the heap and what each is used for,
- allocate memory with `malloc` and `calloc` and release it with `free`,
- check every allocation for failure,
- explain why the size of the allocation must be correct.

## Where data lives

![The memory layout of a running C program: code, globals, heap and stack](../../files/img/memory-layout.png)

| Region | Holds | Lifetime |
|--------|-------|----------|
| Code | the program's machine instructions | the whole run |
| Globals and statics | global and `static` variables | the whole run |
| **Stack** | local variables and function calls | until the function returns |
| **Heap** | memory you request with `malloc` | until you call `free` |

The stack is automatic and fast but its size is fixed and fairly small. The heap is large and flexible, but you manage it yourself. Use the heap when the amount of data is not known until the program runs, when it is very large, or when it must outlive the function that creates it.

## malloc and free

`malloc(n)` asks for `n` bytes and returns a pointer to them, or `NULL` if there is not enough memory. `free(p)` gives the memory back.

![The life of a heap allocation: malloc, check, use, free, set to NULL](../../files/img/malloc-free.png)

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    size_t n = 5;
    int *squares = malloc(n * sizeof *squares);
    if (squares == NULL) {
        fprintf(stderr, "Out of memory\n");
        return 1;
    }

    for (size_t i = 0; i < n; i++) {
        squares[i] = (int)(i * i);
    }
    for (size_t i = 0; i < n; i++) {
        printf("%d ", squares[i]);
    }
    printf("\n");

    free(squares);
    squares = NULL;
    return 0;
}
```

```text
0 1 4 9 16
```

Three habits shown here:

1. **`sizeof *squares`** instead of `sizeof(int)`: if you change the pointer's type, the size follows automatically.
2. **Check for `NULL`** after every allocation. Ignoring a failed allocation means dereferencing `NULL` later.
3. **`free` once, then set the pointer to `NULL`.** Freeing a `NULL` pointer does nothing, which makes accidental second frees harmless.

## calloc

`calloc(count, size)` allocates `count * size` bytes **and sets them all to zero**. It also checks that the multiplication does not overflow.

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *counts = calloc(4, sizeof *counts);
    if (counts == NULL) {
        return 1;
    }
    printf("%d %d %d %d\n", counts[0], counts[1], counts[2], counts[3]);
    free(counts);
    return 0;
}
```

```text
0 0 0 0
```

The memory from `malloc` is **not** initialised and holds leftover data. Never read it before you write it.

## Allocating strings and structures

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    char *name;
    int age;
} Person;

Person *person_create(const char *name, int age) {
    Person *p = malloc(sizeof *p);
    if (p == NULL) {
        return NULL;
    }
    p->name = malloc(strlen(name) + 1);        // +1 for the terminator
    if (p->name == NULL) {
        free(p);
        return NULL;
    }
    memcpy(p->name, name, strlen(name) + 1);
    p->age = age;
    return p;
}

void person_destroy(Person *p) {
    if (p != NULL) {
        free(p->name);
        free(p);
    }
}

int main(void) {
    Person *p = person_create("Asha", 21);
    if (p == NULL) {
        return 1;
    }
    printf("%s is %d\n", p->name, p->age);
    person_destroy(p);
    return 0;
}
```

```text
Asha is 21
```

Notice the **ownership** rule: whoever allocates is responsible for freeing, and a structure that owns memory gets a matching `destroy` function that frees the inner memory first and the structure last. If the second allocation fails, the first one is released, so nothing leaks.

## Common mistakes

- **Not checking for `NULL`.**
- **Allocating one byte too few for a string** (forgetting the `+ 1`).
- **Using `sizeof(p)` for a pointer** where you meant the size of what it points to: `malloc(sizeof(p))` allocates only a pointer's worth.
- **Reading `malloc`'d memory before writing it.**
- **Forgetting to `free`**, or freeing something that did not come from `malloc`.
- **Writing past the end of the allocation.** The heap does not stop you.

## Key points

- Stack variables are automatic; heap memory lives until you `free` it.
- Check the result of `malloc`, use `sizeof *ptr`, free once and set the pointer to `NULL`.
- The code that allocates owns the memory and must make sure it is released.
'''

M14_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- grow an allocation safely with `realloc`,
- recognise memory leaks, use-after-free, double free and heap buffer overflow,
- apply simple rules that prevent them,
- use AddressSanitizer and Valgrind to find them.

## Growing memory with realloc

`realloc(p, new_size)` resizes an allocation. It may move the data to a new place, so always use the pointer it returns. If it fails it returns `NULL` and the **old block is still valid**, so never assign the result straight back to your only pointer:

```c
p = realloc(p, bigger);          // WRONG: if it fails, p is NULL and the old block is leaked
```

Use a temporary instead. Here is a growable array, the basis of many real programs:

```c
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    int *data;
    size_t size;
    size_t capacity;
} IntList;

int list_push(IntList *list, int value) {
    if (list->size == list->capacity) {
        size_t new_capacity = (list->capacity == 0) ? 2 : list->capacity * 2;
        int *bigger = realloc(list->data, new_capacity * sizeof *bigger);
        if (bigger == NULL) {
            return 0;                       // list->data is still valid
        }
        list->data = bigger;
        list->capacity = new_capacity;
    }
    list->data[list->size] = value;
    list->size++;
    return 1;
}

int main(void) {
    IntList list = {NULL, 0, 0};
    long sum = 0;

    for (int i = 1; i <= 10; i++) {
        if (!list_push(&list, i)) {
            free(list.data);
            return 1;
        }
    }
    for (size_t i = 0; i < list.size; i++) {
        sum += list.data[i];
    }
    printf("size=%zu capacity=%zu sum=%ld\n", list.size, list.capacity, sum);
    free(list.data);
    return 0;
}
```

```text
size=10 capacity=16 sum=55
```

Doubling the capacity means that growing is rare, so pushing is fast on average. The capacity went 2, 4, 8, 16.

## The four memory bugs

| Bug | What it is | Typical effect |
|-----|------------|----------------|
| **Memory leak** | memory is allocated and never freed, and the last pointer is lost | a long-running program grows until it is killed |
| **Use after free** | using a pointer after `free` | reads stale data or corrupts someone else's memory |
| **Double free** | calling `free` twice on the same pointer | heap corruption, often a crash |
| **Heap buffer overflow** | writing past the end of an allocation | corrupts the heap, a classic security hole |

Each of these fragments is a mistake. Study them, but do not copy them:

```c
void leak(void) {
    int *p = malloc(100 * sizeof *p);
    p[0] = 1;
}                                   // p goes out of scope: the 400 bytes are lost

int *use_after_free(void) {
    int *p = malloc(sizeof *p);
    *p = 7;
    free(p);
    return p;                       // the caller receives a dangling pointer
}

void double_free(void) {
    int *p = malloc(sizeof *p);
    free(p);
    free(p);                        // undefined behaviour
}

void overflow(void) {
    int *a = malloc(4 * sizeof *a);
    a[4] = 1;                       // one past the end of a 4-element block
    free(a);
}
```

None of them is necessarily reported when you run the program. They may appear to work for months.

## Rules that prevent them

1. **Every `malloc` has exactly one `free`**, on every path, including early returns and error paths.
2. **Decide who owns each block** and write it in a comment. The owner frees.
3. **Set a pointer to `NULL` after `free`**, so that a second `free` is harmless and a use-after-free fails loudly.
4. **Keep the size next to the pointer** (a `size` field or a parameter) and check every index against it.
5. **Allocate and free in matching places**: a `create` function with a `destroy` function.
6. **Do not keep copies of a pointer** that you are about to free or `realloc`; the copies dangle.

## A clean error path

When a function allocates several things, release what you already have if a later step fails:

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *a = malloc(100 * sizeof *a);
    int *b = malloc(100 * sizeof *b);
    if (a == NULL || b == NULL) {
        free(a);                    // free(NULL) is allowed
        free(b);
        fprintf(stderr, "Out of memory\n");
        return 1;
    }
    a[0] = 1;
    b[0] = 2;
    printf("%d\n", a[0] + b[0]);
    free(a);
    free(b);
    return 0;
}
```

```text
3
```

## Finding the bugs with tools

You cannot rely on eyes alone. Two tools find these bugs for you.

**AddressSanitizer** is built into GCC and Clang. Compile with it and run normally:

```text
gcc -std=c17 -g -fsanitize=address,undefined -o program program.c
./program
```

It stops at the first invalid access and prints the kind of error (for example `heap-buffer-overflow` or `heap-use-after-free`), the line where it happened and the line where the memory was allocated. It also reports leaks when the program exits.

**Valgrind** runs an unmodified, `-g` compiled program on Linux and reports invalid reads and writes and leaks (`valgrind --leak-check=full ./program`). The two tools have the same goal; use whichever is available. AddressSanitizer is available in GCC and Clang on Linux, in Clang on macOS and in Microsoft's Visual C++ compiler on Windows. If your toolchain does not include it (for example the MinGW-w64 GCC from MSYS2), run the program under Valgrind in WSL or on a Linux machine.

Use them on every program from this module on. A clean run, with no errors and no leaks, is the standard to aim for.

## Common mistakes

- **`p = realloc(p, n)`** that loses the original on failure.
- **Freeing a pointer into the middle of a block** or one that was not returned by `malloc`.
- **Using memory after the function that owns it has freed it.**
- **Calling `free` on a stack variable or on a string literal.**

## Key points

- Use a temporary pointer with `realloc`.
- Leaks, use-after-free, double free and overflow are the four heap bugs; ownership and `NULL` after `free` prevent most of them.
- Run AddressSanitizer or Valgrind on your programs.
'''

M14_EX = r'''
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
'''

M14_QZ = r'''
## Questions

1. What is the difference between stack and heap memory?
2. What does `malloc` return when it fails?
3. Why write `malloc(n * sizeof *p)` instead of `malloc(n * sizeof(int))`?
4. What is the danger in `p = realloc(p, new_size);`?
5. Name the four heap memory bugs.
6. Why set a pointer to `NULL` after `free`?

## Answers

1. Stack memory is automatic and released when a function returns; heap memory is requested explicitly and lives until you free it.
2. `NULL`.
3. The size automatically follows the pointer's type if the type is changed later.
4. If `realloc` fails it returns `NULL`, and `p` is overwritten so the original block can no longer be freed (a leak).
5. Memory leak, use after free, double free and heap buffer overflow.
6. `free(NULL)` is harmless, so an accidental second free does nothing, and a use after free fails at once instead of corrupting memory silently.
'''

M15_L1 = r'''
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
'''

M15_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- store and load records in a binary file with `fwrite` and `fread`,
- move around a file with `fseek`, `ftell` and `rewind`,
- tell the end of a file from a read error,
- delete and rename files.

## Binary files

A text file stores values as characters. A **binary file** stores the bytes exactly as they are in memory, which is compact and makes every record the same size. Open with `"wb"` and `"rb"` and use `fwrite` and `fread`:

```c
size_t fwrite(const void *data, size_t size, size_t count, FILE *f);
size_t fread(void *data, size_t size, size_t count, FILE *f);
```

Both return the number of **items** transferred; if it is less than `count` something went wrong or the file ended.

```c
#include <stdio.h>

struct Record {
    int id;
    double score;
};

int main(void) {
    struct Record out[3] = {{1, 88.5}, {2, 72.0}, {3, 95.25}};

    FILE *f = fopen("records.bin", "wb");
    if (f == NULL) {
        perror("Cannot create records.bin");
        return 1;
    }
    if (fwrite(out, sizeof out[0], 3, f) != 3) {
        perror("Write failed");
        fclose(f);
        return 1;
    }
    fclose(f);

    struct Record in[3];
    f = fopen("records.bin", "rb");
    if (f == NULL) {
        perror("Cannot open records.bin");
        return 1;
    }
    size_t got = fread(in, sizeof in[0], 3, f);
    fclose(f);

    printf("read %zu records\n", got);
    for (size_t i = 0; i < got; i++) {
        printf("id %d score %.2f\n", in[i].id, in[i].score);
    }
    return 0;
}
```

```text
read 3 records
id 1 score 88.50
id 2 score 72.00
id 3 score 95.25
```

Binary files written this way are only portable between programs built the same way: structure padding, `int` size and byte order can differ between systems and compilers. For files that are shared between systems, use a text format.

## Jumping to a record: fseek and ftell

`fseek(f, offset, origin)` moves the position, with origin `SEEK_SET` (start), `SEEK_CUR` (current) or `SEEK_END`. `ftell(f)` returns the current position. Because every record has the same size, record number `i` starts at `i * sizeof(record)`.

```c
#include <stdio.h>

struct Record {
    int id;
    double score;
};

int main(void) {
    FILE *f = fopen("records.bin", "rb");
    if (f == NULL) {
        perror("Cannot open records.bin");
        return 1;
    }

    struct Record r;
    if (fseek(f, (long)sizeof r * 1, SEEK_SET) != 0) {      // skip to the second record
        perror("Seek failed");
        fclose(f);
        return 1;
    }
    if (fread(&r, sizeof r, 1, f) == 1) {
        printf("second record: id %d score %.2f\n", r.id, r.score);
    }

    fseek(f, 0, SEEK_END);
    printf("file size: %ld bytes, %ld records\n", ftell(f), ftell(f) / (long)sizeof r);
    fclose(f);
    return 0;
}
```

If the previous program ran first, the output is:

```text
second record: id 2 score 72.00
file size: 48 bytes, 3 records
```

The 48 bytes assume a 16-byte `struct Record` (4-byte `int`, 4 bytes of padding, 8-byte `double`), which is typical on 64-bit systems. Use `rewind(f)` to go back to the start.

## End of file or error?

When a read returns less than expected, find out why:

```c
if (ferror(f)) {
    perror("Read error");
} else if (feof(f)) {
    printf("Reached the end of the file\n");
}
```

## Deleting and renaming

`remove("old.tmp")` deletes a file and `rename("a.tmp", "a.txt")` renames it. Both return 0 on success and need an error check. A safe way to update a file is to write a new file next to it and, once it is closed without error, rename it over the original.

## Error handling checklist

- check every `fopen`, `fread`, `fwrite`, `fseek` and `fclose`,
- close every file on every path, including error paths,
- never trust a record count read from a file without checking it against the file size or a limit before allocating memory,
- treat file contents as untrusted input: validate lengths and ranges.

## Common mistakes

- **Writing a struct that contains a pointer.** Only the address is saved, which is meaningless when loaded again.
- **Using `"w"` instead of `"wb"`** on Windows, which changes new lines in the data.
- **Mixing up the count and size arguments**, so the return value no longer means "records".
- **Reading with `fread` into a `char` buffer and printing it as a string** without adding a terminator.

## Key points

- `fwrite` and `fread` move whole records; check that they transferred as many items as you asked for.
- `fseek` and `ftell` give random access to fixed-size records.
- Binary layouts are not portable; validate everything you read.
'''

M15_EX = r'''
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
'''

M15_QZ = r'''
## Questions

1. What does `fopen` return when it fails?
2. What is the difference between modes `"w"` and `"a"`?
3. Why should you not use `while (!feof(f))` as the loop condition?
4. What do `fwrite` and `fread` return?
5. Why can a binary file written by one program fail to load in another?
6. Why does `fgetc` return an `int`?

## Answers

1. `NULL`.
2. `"w"` erases an existing file (or creates it); `"a"` keeps the contents and adds to the end.
3. `feof` is only true after a read has already failed, so the loop runs once too often. Test the return value of the read function.
4. The number of items transferred, which is less than requested on error or end of file.
5. Padding, type sizes and byte order can differ between compilers and systems.
6. So that `EOF` (a negative value) cannot be confused with any valid character value.
'''

M16_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- explain what the preprocessor does before compilation,
- use `#include`, `#define` and conditional compilation,
- write function-like macros safely and know when not to,
- use include guards.

## What the preprocessor does

Before the compiler sees your code, the **preprocessor** handles every line that starts with `#`. It works on text: it pastes files in, replaces names and removes code that is switched off. It knows nothing about C types.

## #include

```c
#include <stdio.h>        // search the system header folders
#include "mathutil.h"     // search the current folder first, then the system
```

Use angle brackets for the standard library and quotes for your own headers.

## #define

An **object-like macro** replaces a name with text.

```c
#include <stdio.h>

#define MAX_STUDENTS 30
#define PROGRAM_NAME "Gradebook"

int main(void) {
    int marks[MAX_STUDENTS] = {0};
    printf("%s holds %zu students\n", PROGRAM_NAME, sizeof marks / sizeof marks[0]);
    return 0;
}
```

```text
Gradebook holds 30 students
```

Use capital letters for macros. Prefer `const` variables for typed values, and `enum` for a group of related integers, but a macro is still the right tool for an array size in older code and for conditional compilation.

## Function-like macros and their traps

A macro with parameters is substituted as text, which causes surprises.

```c
#include <stdio.h>

#define BAD_SQUARE(x) x * x
#define SQUARE(x) ((x) * (x))

int main(void) {
    printf("%d\n", BAD_SQUARE(1 + 2));
    printf("%d\n", SQUARE(1 + 2));
    return 0;
}
```

```text
5
9
```

`BAD_SQUARE(1 + 2)` becomes `1 + 2 * 1 + 2`, which is 5. Always put **every parameter and the whole expression in brackets**. A second trap is that a macro argument is evaluated each time it appears: `SQUARE(i++)` increments `i` twice, which is undefined behaviour. When you need a small function, write a real function:

```c
static inline int square(int x) {
    return x * x;
}
```

It has a type, checks its arguments and evaluates them once.

## Conditional compilation

`#if`, `#ifdef`, `#ifndef`, `#else` and `#endif` include or remove code. A classic use is debug output that you can switch on from the command line:

```c
#include <stdio.h>

int main(void) {
    int total = 0;
    for (int i = 1; i <= 3; i++) {
        total += i;
#ifdef DEBUG
        printf("debug: i=%d total=%d\n", i, total);
#endif
    }
    printf("Total: %d\n", total);
    return 0;
}
```

Compiled normally the output is:

```text
Total: 6
```

Compiled with `gcc -DDEBUG ...` (which defines `DEBUG`) it is:

```text
debug: i=1 total=1
debug: i=2 total=3
debug: i=3 total=6
Total: 6
```

You can also select code by platform, for example `#ifdef _WIN32`.

## Predefined macros

| Macro | Value |
|-------|-------|
| `__FILE__` | the name of the source file |
| `__LINE__` | the current line number |
| `__func__` | the name of the current function (not a macro, but available in C99) |
| `__DATE__`, `__TIME__` | when the file was compiled |

They are useful in a logging macro:

```c
#define LOG(msg) fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, (msg))
```

## Include guards

If the same header is included twice in one file, its declarations are repeated, which can be an error. An **include guard** prevents that:

```c
#ifndef MATHUTIL_H
#define MATHUTIL_H

/* declarations go here */

#endif /* MATHUTIL_H */
```

The first time the header is read, `MATHUTIL_H` is not defined, so the content is kept and the name is defined. On a second read the whole block is skipped. Give every header a guard.

## Common mistakes

- **Missing brackets in a macro.**
- **A semicolon at the end of an object-like macro:** `#define N 10;` pastes the `;` everywhere.
- **Macro arguments with side effects.**
- **A header without an include guard.**
- **Using macros where a function or `const` would be checked by the compiler.**

## Key points

- The preprocessor works on text before compilation.
- Parenthesise macro parameters; prefer `static inline` functions and `const`.
- Use `#ifdef` for optional code and include guards in every header.
'''

M16_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- split a program into a header and several source files,
- decide what belongs in a header and what does not,
- compile and link several files together,
- use `static` to keep helpers private to one file.

## Why split a program

A larger program is easier to read, test and share when it is divided into modules, each with one purpose. In C a module is usually a pair of files:

| File | Contains |
|------|----------|
| `name.h` (header) | the **interface**: function prototypes, type definitions, constants |
| `name.c` (source) | the **implementation**: the function bodies |

Other files include the header to learn what is available; the linker joins the compiled sources.

## Example: a small maths module

The header declares what the module offers:

```c
/* file: mathutil.h */
#ifndef MATHUTIL_H
#define MATHUTIL_H

int clamp(int value, int low, int high);
long sum_to(int n);

#endif /* MATHUTIL_H */
```

The source file implements it. It includes its own header so that the compiler checks that the definitions match the prototypes:

```c
/* file: mathutil.c */
#include "mathutil.h"

static int is_valid_range(int low, int high) {
    return low <= high;
}

int clamp(int value, int low, int high) {
    if (!is_valid_range(low, high)) {
        return value;
    }
    if (value < low) {
        return low;
    }
    if (value > high) {
        return high;
    }
    return value;
}

long sum_to(int n) {
    long total = 0;
    for (int i = 1; i <= n; i++) {
        total += i;
    }
    return total;
}
```

The program uses it:

```c
/* file: main.c */
#include <stdio.h>
#include "mathutil.h"

int main(void) {
    printf("clamp(150, 0, 100) = %d\n", clamp(150, 0, 100));
    printf("clamp(-5, 0, 100) = %d\n", clamp(-5, 0, 100));
    printf("sum_to(100) = %ld\n", sum_to(100));
    return 0;
}
```

Compile both sources and link them in one command:

```text
gcc -std=c17 -Wall -Wextra -o app main.c mathutil.c
./app
```

```text
clamp(150, 0, 100) = 100
clamp(-5, 0, 100) = 0
sum_to(100) = 5050
```

Or compile separately, which matters for large projects because only changed files need to be rebuilt:

```text
gcc -std=c17 -Wall -Wextra -c main.c
gcc -std=c17 -Wall -Wextra -c mathutil.c
gcc -o app main.o mathutil.o
```

## What belongs in a header

| Put in a header | Do not put in a header |
|-----------------|------------------------|
| function prototypes | function bodies (except `static inline`) |
| `typedef`, `struct`, `enum` definitions | variable definitions such as `int count = 0;` |
| `#define` constants and macros | code that runs |
| `extern` declarations for shared globals | `#include` of another `.c` file |

A variable defined in a header would be defined once in every file that includes it, and the linker reports **multiple definition** errors.

## static for private helpers

A function declared `static` at file level is visible only inside its file. `is_valid_range` above cannot be called from `main.c`, and another file can define its own function with the same name without a clash. Make every helper that is not part of the interface `static`.

## Sharing a global (rarely)

If two files must share a global variable, define it in one `.c` file and declare it in the header with `extern`:

```c
/* in config.h */
extern int verbose;

/* in config.c */
int verbose = 0;
```

Prefer passing values as parameters; shared globals make a program hard to follow.

## Common mistakes

- **Forgetting to list every `.c` file** in the compile command: the linker reports `undefined reference`.
- **A prototype that does not match the definition**, which the compiler catches only if the `.c` file includes its own header.
- **Defining a variable in a header.**
- **No include guard.**
- **A circular include** where two headers include each other. Use a forward declaration, or restructure.

## Key points

- A header states the interface; the source file provides the implementation.
- Compile every source file and link the results.
- Use include guards in headers and `static` for private functions.
'''

M16_EX = r'''
## Exercises

### Exercise 1: safe macros
Write `MAX(a, b)` and `ABS(x)` macros with all brackets in place. Then show one case where `MAX(i++, j)` behaves badly and replace it with an inline function.

### Exercise 2: debug switch
Add an `#ifdef TRACE` section to a program that prints each loop pass. Show the output both with and without `-DTRACE`.

### Exercise 3: a string module
Create `strutil.h` and `strutil.c` with `size_t count_char(const char *s, char c)`, and use it from `main.c`.

### Exercise 4: find the error
A header `point.h` contains `int origin_x = 0;` and is included by two `.c` files. What happens when you link, and how do you fix it?

## Worked solutions

**Exercise 1.**

```c
#include <stdio.h>

#define MAX(a, b) (((a) > (b)) ? (a) : (b))
#define ABS(x) (((x) < 0) ? -(x) : (x))

static inline int max_int(int a, int b) {
    return (a > b) ? a : b;
}

int main(void) {
    int i = 5, j = 3;
    printf("%d %d\n", MAX(4, 9), ABS(-7));
    printf("%d\n", max_int(i++, j));
    printf("i is %d\n", i);
    return 0;
}
```

```text
9 7
5
i is 6
```

With `MAX(i++, j)` the macro would write `i++` twice (once in the comparison and once in the result), incrementing `i` twice and possibly returning the wrong value. The inline function evaluates each argument once.

**Exercise 2.**

```c
#include <stdio.h>

int main(void) {
    int sum = 0;
    for (int i = 1; i <= 3; i++) {
        sum += i * i;
#ifdef TRACE
        printf("trace: i=%d sum=%d\n", i, sum);
#endif
    }
    printf("sum of squares: %d\n", sum);
    return 0;
}
```

Without `-DTRACE`:

```text
sum of squares: 14
```

With `-DTRACE`:

```text
trace: i=1 sum=1
trace: i=2 sum=5
trace: i=3 sum=14
sum of squares: 14
```

**Exercise 3.**

```c
/* file: strutil.h */
#ifndef STRUTIL_H
#define STRUTIL_H

#include <stddef.h>

size_t count_char(const char *s, char c);

#endif /* STRUTIL_H */
```

```c
/* file: strutil.c */
#include "strutil.h"

size_t count_char(const char *s, char c) {
    size_t count = 0;
    for (; *s != '\0'; s++) {
        if (*s == c) {
            count++;
        }
    }
    return count;
}
```

```c
/* file: main.c */
#include <stdio.h>
#include "strutil.h"

int main(void) {
    printf("%zu\n", count_char("mississippi", 's'));
    return 0;
}
```

Build with `gcc -std=c17 -Wall -Wextra -o app main.c strutil.c`.

```text
4
```

**Exercise 4.** Each `.c` file that includes `point.h` gets its own definition of `origin_x`, and the linker stops with `multiple definition of origin_x`. Declare it in the header with `extern int origin_x;` and define it (`int origin_x = 0;`) in exactly one `.c` file.
'''

M16_QZ = r'''
## Questions

1. What does the preprocessor do, and when?
2. What is the difference between `#include <x.h>` and `#include "x.h"`?
3. Why is `#define SQUARE(x) x * x` dangerous?
4. What does an include guard prevent?
5. What goes in a header file and what goes in a source file?
6. What does `static` mean on a file-level function?

## Answers

1. It processes lines starting with `#` (inserting files, replacing macros, selecting code) as text, before the compiler runs.
2. Angle brackets search the system header folders; quotes search the current folder first.
3. The argument is substituted as text without brackets, so `SQUARE(1 + 2)` becomes `1 + 2 * 1 + 2`.
4. The same header being processed twice in one source file, which would repeat its declarations.
5. A header holds the interface (prototypes, types, constants); a source file holds the implementation (function bodies, variable definitions).
6. The function is visible only within that file.
'''

M17_L1 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- classify a bug as a compile, link, run-time or logic error,
- use compiler warnings, `printf` tracing and `assert` to locate bugs,
- step through a program with `gdb`,
- use sanitizers to find memory errors,
- apply a repeatable debugging method.

## Four kinds of error

| Kind | Found by | Example |
|------|----------|---------|
| Compile error | the compiler | missing semicolon |
| Link error | the linker | `undefined reference to 'helper'` |
| Run-time error | the running program | crash, segmentation fault |
| Logic error | you, by checking results | the program runs but prints the wrong answer |

Logic errors and memory errors are the hardest because the program may not crash at all.

## A debugging method

1. **Reproduce** the problem with the smallest input that shows it.
2. **Read** the message or output carefully, from the first error down.
3. **Form a hypothesis** about the cause.
4. **Test** it by printing values, stepping or adding a check.
5. **Fix one thing** and run again.
6. **Keep a test** so that the bug cannot return unnoticed.

Change one thing at a time, and do not guess at random.

## Let the compiler help

Compile with `-std=c17 -Wall -Wextra -Wpedantic -g`. Treat warnings as errors to fix. Many real bugs are only a warning away: uninitialised variables, wrong format specifiers, unused results, missing `return`, assignment inside a condition.

## Tracing with printf

Printing intermediate values shows where reality leaves your expectation. Print to `stderr` so that the trace does not mix with normal output.

```c
#include <stdio.h>

int sum_of_evens(const int *a, size_t n) {
    int total = 0;
    for (size_t i = 0; i < n; i++) {
        if (a[i] % 2 == 0) {
            total += a[i];
            fprintf(stderr, "trace: added a[%zu]=%d total=%d\n", i, a[i], total);
        }
    }
    return total;
}

int main(void) {
    int data[] = {3, 8, 5, 6, 7};
    printf("Sum of evens: %d\n", sum_of_evens(data, 5));
    return 0;
}
```

```text
trace: added a[1]=8 total=8
trace: added a[3]=6 total=14
Sum of evens: 14
```

Remove the trace afterwards, or put it between `#ifdef DEBUG` lines.

## assert: check your own assumptions

`assert(condition)` from `<assert.h>` stops the program with the file, line and condition if the condition is false. Use it for things that must be true if the code is correct (not for user input errors).

```c
#include <assert.h>
#include <stdio.h>

double average(const int *values, size_t n) {
    assert(values != NULL);
    assert(n > 0);
    long total = 0;
    for (size_t i = 0; i < n; i++) {
        total += values[i];
    }
    return (double)total / (double)n;
}

int main(void) {
    int v[] = {10, 20, 30};
    printf("Average: %.1f\n", average(v, 3));
    return 0;
}
```

```text
Average: 20.0
```

Calling `average(v, 0)` would stop with a message such as `Assertion 'n > 0' failed` instead of dividing by zero. Compiling with `-DNDEBUG` removes the checks, so never put code with side effects inside an `assert`.

## Stepping with gdb

A debugger runs your program under your control. Compile with `-g`, then:

```text
gdb ./program
```

| Command | Effect |
|---------|--------|
| `break main` or `break file.c:25` | stop at a function or a line |
| `run` | start the program |
| `next` / `step` | run the next line / step into a function call |
| `print total` | show a variable; `print a[1]`, `print *p` also work |
| `backtrace` | show the chain of function calls |
| `watch total` | stop whenever `total` changes |
| `continue` | run until the next stop |
| `quit` | leave `gdb` |

After a crash, `run` followed by `backtrace` tells you which function and line failed and who called it. Visual Studio Code and other editors offer the same features with buttons.

## Sanitizers and Valgrind

Compile with `-fsanitize=address,undefined -g` to detect out-of-bounds access, use after free, leaks, signed overflow and more (module 14). The output of an out-of-bounds write looks like this (abbreviated; the wording and addresses differ between versions):

```text
ERROR: AddressSanitizer: stack-buffer-overflow ...
WRITE of size 4 at ...
    #0 0x... in main demo.c:6
```

The first stack line names the file and line of the bad access.

## A catalogue of common bugs

| Symptom | Likely cause |
|---------|--------------|
| Segmentation fault | `NULL` or dangling pointer, array index far out of range, stack overflow from endless recursion |
| Different output on each run | uninitialised variable or undefined behaviour |
| Correct on small input, wrong on large | integer overflow, fixed-size buffer too small |
| Loop runs one time too many or too few | off-by-one in the condition |
| String prints garbage after the text | missing terminator |
| Memory use keeps growing | leak |
| Output appears only at the end or is missing before a crash | output is buffered: end lines with `\n` or flush with `fflush(stdout)` |

## Common mistakes

- **Fixing symptoms.** Find the cause before changing code.
- **Changing several things at once.**
- **Ignoring a warning because the program "works".**
- **Debugging without `-g`**, so that the debugger shows no names or lines.
- **Leaving trace output in finished code.**

## Key points

- Reproduce, hypothesise, test, fix one thing.
- Warnings, tracing, `assert`, `gdb` and sanitizers each find different kinds of bug.
- A bug you have found deserves a test that would catch it again.
'''

M17_L2 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- turn a written problem into requirements and a list of operations,
- choose data structures for a small application,
- decide what each function owns and who frees what,
- write a test plan before you write the code.

## The brief

You will build a **Contact Book**, a small program that keeps names and phone numbers in memory, searches them, and saves and loads them from a text file. It combines almost everything in this course: structures, a growable array on the heap, strings, pointers, functions and file handling.

### Requirements

1. Hold any number of contacts (the list grows as needed).
2. Add a contact with a name and phone number.
3. List all contacts in neat columns.
4. Find a contact by exact name.
5. Save all contacts to a text file, one per line as `name,phone`.
6. Load contacts from that file.
7. Never overflow a buffer, never leak memory and report errors instead of crashing.

### Constraints

- Names are at most 31 characters and phone numbers at most 15.
- Standard library only; C17; no warnings with `-Wall -Wextra`.

## Design the data

```c
typedef struct {
    char name[32];
    char phone[16];
} Contact;

typedef struct {
    Contact *items;      /* heap array, owned by the book */
    size_t size;         /* contacts stored */
    size_t capacity;     /* contacts that fit */
} ContactBook;
```

A `Contact` stores its text in fixed arrays, so a contact can be copied with a simple assignment and the file format is easy. The `ContactBook` owns the heap array. This is the same pattern as `IntList` in module 14.

## Design the functions

| Function | Purpose | Returns |
|----------|---------|---------|
| `book_init` | start with an empty book | nothing |
| `book_free` | release the array, reset the book | nothing |
| `book_add` | validate lengths, grow if full, copy the text | 1 on success, 0 on failure |
| `book_find` | search by exact name | pointer to the contact, or `NULL` |
| `book_print` | print one line per contact | nothing |
| `book_save` | write `name,phone` lines | 1 on success, 0 on failure |
| `book_load` | read lines and add contacts | 1 on success, 0 on failure |

Each function either does one clear job or reports failure through its return value. Functions that only read take `const` pointers.

## Decide ownership

- `main` creates a `ContactBook` on the stack; the book owns `items`.
- `book_add` may call `realloc`, so no one may keep a pointer into `items` across an add.
- `book_find` returns a pointer into `items` that stays valid only until the next add or free. Copy what you need.
- `book_free` is called exactly once for each book, on every path.

## Plan for failure

| What can fail | Handling |
|---------------|----------|
| name or phone too long | `book_add` returns 0, nothing is stored |
| `realloc` returns `NULL` | the old array stays valid; `book_add` returns 0 |
| file cannot be opened | the function returns 0 and `main` prints a message |
| a line has no comma | skip it |

## Test plan (written before the code)

| Test | Expected |
|------|----------|
| add three contacts | size 3 |
| find an existing name | its number |
| find a missing name | `NULL` |
| add a 40-character name | refused, size unchanged |
| save, then load into a new book | same size and same entries |
| load a file that does not exist | returns 0 without a crash |
| run under AddressSanitizer | no errors, no leaks |

## Common mistakes

- **Writing code before the design.** Ten minutes of planning save an hour of debugging.
- **Making the buffers "big enough" instead of checking lengths.**
- **Forgetting that `realloc` can move the array**, which invalidates earlier pointers.
- **Testing only the good path.**

## Key points

- Start from requirements, then data, then functions, then ownership and failure handling.
- Write the test plan first; it tells you when you are finished.
- The pattern "a struct that owns a heap array, with `init`, `add` and `free`" appears in most C programs.
'''

M17_L3 = r'''
## Learning objectives

By the end of this lesson you will be able to:

- implement the Contact Book from its design,
- use `snprintf`, `realloc`, `strcmp` and file functions together safely,
- run the finished program and compare its output with the expected output,
- check it with AddressSanitizer.

## The complete program

Save this as `contacts.c`. Read it from top to bottom: each function matches the design table.

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define NAME_MAX_LEN 32
#define PHONE_MAX_LEN 16

typedef struct {
    char name[NAME_MAX_LEN];
    char phone[PHONE_MAX_LEN];
} Contact;

typedef struct {
    Contact *items;
    size_t size;
    size_t capacity;
} ContactBook;

static void book_init(ContactBook *book) {
    book->items = NULL;
    book->size = 0;
    book->capacity = 0;
}

static void book_free(ContactBook *book) {
    free(book->items);
    book_init(book);
}

static int book_add(ContactBook *book, const char *name, const char *phone) {
    if (strlen(name) >= NAME_MAX_LEN || strlen(phone) >= PHONE_MAX_LEN) {
        return 0;
    }
    if (book->size == book->capacity) {
        size_t new_capacity = (book->capacity == 0) ? 4 : book->capacity * 2;
        Contact *bigger = realloc(book->items, new_capacity * sizeof *bigger);
        if (bigger == NULL) {
            return 0;
        }
        book->items = bigger;
        book->capacity = new_capacity;
    }
    Contact *slot = &book->items[book->size];
    snprintf(slot->name, sizeof slot->name, "%s", name);
    snprintf(slot->phone, sizeof slot->phone, "%s", phone);
    book->size++;
    return 1;
}

static const Contact *book_find(const ContactBook *book, const char *name) {
    for (size_t i = 0; i < book->size; i++) {
        if (strcmp(book->items[i].name, name) == 0) {
            return &book->items[i];
        }
    }
    return NULL;
}

static void book_print(const ContactBook *book) {
    for (size_t i = 0; i < book->size; i++) {
        printf("%-12s %s\n", book->items[i].name, book->items[i].phone);
    }
}

static int book_save(const ContactBook *book, const char *path) {
    FILE *f = fopen(path, "w");
    if (f == NULL) {
        return 0;
    }
    for (size_t i = 0; i < book->size; i++) {
        fprintf(f, "%s,%s\n", book->items[i].name, book->items[i].phone);
    }
    return fclose(f) == 0;
}

static int book_load(ContactBook *book, const char *path) {
    FILE *f = fopen(path, "r");
    if (f == NULL) {
        return 0;
    }
    char line[NAME_MAX_LEN + PHONE_MAX_LEN + 4];
    while (fgets(line, sizeof line, f) != NULL) {
        line[strcspn(line, "\n")] = '\0';
        char *comma = strchr(line, ',');
        if (comma == NULL) {
            continue;                       /* not a valid line: skip it */
        }
        *comma = '\0';
        if (!book_add(book, line, comma + 1)) {
            fclose(f);
            return 0;
        }
    }
    fclose(f);
    return 1;
}

int main(void) {
    ContactBook book;
    book_init(&book);

    book_add(&book, "Asha", "98450-11111");
    book_add(&book, "Ravi", "98450-22222");
    book_add(&book, "Meera", "98450-33333");

    printf("Contacts: %zu\n", book.size);
    book_print(&book);

    const Contact *found = book_find(&book, "Ravi");
    printf("Found Ravi: %s\n", found != NULL ? found->phone : "(none)");
    printf("Found Zoya: %s\n", book_find(&book, "Zoya") != NULL ? "yes" : "no");

    if (!book_save(&book, "contacts.txt")) {
        fprintf(stderr, "Could not save contacts.txt\n");
        book_free(&book);
        return 1;
    }

    ContactBook copy;
    book_init(&copy);
    if (!book_load(&copy, "contacts.txt")) {
        fprintf(stderr, "Could not load contacts.txt\n");
        book_free(&book);
        book_free(&copy);
        return 1;
    }
    printf("Reloaded: %zu contacts\n", copy.size);

    book_free(&book);
    book_free(&copy);
    return 0;
}
```

Compile and run:

```text
gcc -std=c17 -Wall -Wextra -g -fsanitize=address,undefined -o contacts contacts.c
./contacts
```

Expected output, with no sanitizer messages:

```text
Contacts: 3
Asha         98450-11111
Ravi         98450-22222
Meera        98450-33333
Found Ravi: 98450-22222
Found Zoya: no
Reloaded: 3 contacts
```

After the run, `contacts.txt` contains:

```text
Asha,98450-11111
Ravi,98450-22222
Meera,98450-33333
```

## How the design decisions show up in the code

- **Lengths are checked, not assumed.** `book_add` refuses a name of 32 or more characters, and `snprintf` is bounded by `sizeof slot->name` as a second line of defence.
- **`realloc` is used safely.** The result goes into `bigger`; `book->items` is replaced only when it succeeds.
- **One owner, one free.** `book_free` is called for each book on every path, including the error branch in `main`.
- **Failure is reported.** The save and load functions return 0 and `main` prints a message and returns a non-zero status.
- **`static` keeps the helpers private** to this file, and read-only functions take `const` pointers.
- **The line buffer is big enough** for the longest valid line: 31 + 1 + 15 characters plus the newline and the terminator is 49, and the buffer has 52 bytes.

## Run your own tests

Work through the test plan from the previous lesson. For example, to test the length check, add this line before the printing in `main` and compare the result:

```c
printf("Long name accepted: %d\n",
       book_add(&book, "A name that is certainly much longer than thirty-one characters", "1"));
```

It prints `Long name accepted: 0`, and the book still holds the same contacts.

## Common mistakes

- **Using the pointer returned by `book_find` after adding another contact.** The array may have moved.
- **Saving names that contain a comma.** The simple file format cannot hold them; the extension tasks suggest solutions.
- **Not running the sanitizer.** A leak or an overflow would otherwise go unnoticed.

## Key points

- The finished program is only about 130 lines because each function does one job.
- Bounded copies, safe `realloc`, a single owner and checked file operations are what make C code safe in practice.
- Compile with warnings and sanitizers and compare the output against the expected output.
'''

M17_EX = r'''
## Extension tasks

Each task extends the Contact Book. Keep it compiling without warnings and run each version under AddressSanitizer.

### Task 1: remove a contact
Write `int book_remove(ContactBook *book, const char *name)` that deletes the first contact with that name by moving the later contacts down one place. Return 1 if one was removed.

### Task 2: sort
Sort the contacts by name with `qsort` and a comparison function, then print them.

### Task 3: update a phone number
Write `int book_update(ContactBook *book, const char *name, const char *new_phone)` with the same length checks as `book_add`.

### Task 4: an interactive menu
Add a loop that reads a command line with `fgets` (`add`, `list`, `find`, `quit`) and calls the matching function. Reject invalid input politely.

### Task 5: commas in names
Change the file format so that names containing commas survive a save and a load (for example by saving each field on its own line, or by quoting).

## Worked solutions

**Task 1.** Shift the later elements one place to the left with `memmove`, which is safe for overlapping memory:

```c
static int book_remove(ContactBook *book, const char *name) {
    for (size_t i = 0; i < book->size; i++) {
        if (strcmp(book->items[i].name, name) == 0) {
            memmove(&book->items[i], &book->items[i + 1],
                    (book->size - i - 1) * sizeof book->items[i]);
            book->size--;
            return 1;
        }
    }
    return 0;
}
```

When the removed contact is the last one, the count passed to `memmove` is 0, which is allowed.

**Task 2.**

```c
static int compare_by_name(const void *a, const void *b) {
    const Contact *x = a;
    const Contact *y = b;
    return strcmp(x->name, y->name);
}

/* in main, after adding: */
qsort(book.items, book.size, sizeof book.items[0], compare_by_name);
```

With the three contacts from the lesson the list then prints in the order Asha, Meera, Ravi. If `book.size` is 0, skip the call.

**Task 3.**

```c
static int book_update(ContactBook *book, const char *name, const char *new_phone) {
    if (strlen(new_phone) >= PHONE_MAX_LEN) {
        return 0;
    }
    for (size_t i = 0; i < book->size; i++) {
        if (strcmp(book->items[i].name, name) == 0) {
            snprintf(book->items[i].phone, sizeof book->items[i].phone, "%s", new_phone);
            return 1;
        }
    }
    return 0;
}
```

**Task 4.** Read each command with `fgets` and compare the first word with `strcmp`. Use `sscanf(line, "%31s %15s %15s", ...)` with widths, check the number of fields returned, and print `Unknown command` otherwise. Stop at `quit` or at the end of input (`fgets` returns `NULL`).

**Task 5.** The simplest safe format stores each contact on **two lines**, the name and then the phone number. Reading then takes two `fgets` calls per contact and has no separator that a name could contain. If you prefer one line, quote the name and escape quotes inside it, and write a small parser; this is more work and easier to get wrong.
'''

M17_QZ = r'''
## Project review checklist

Tick each item honestly. For every item you cannot tick, fix the program and check again.

### Correctness

1. The program produces the expected output from the lesson.
2. A contact added after the book is full is stored (the book grew).
3. Finding a name that does not exist returns `NULL` and the program says so.
4. Save followed by load gives an identical list.

### Safety

5. No name or phone number longer than its limit is ever copied.
6. Every `malloc`/`realloc` result is checked; `realloc` never overwrites the only copy of the pointer.
7. `book_free` is called once per book, on every path.
8. Every `fopen` is checked and every opened file is closed.
9. The program runs under `-fsanitize=address,undefined` with no errors and no leaks.

### Quality

10. It compiles with `-std=c17 -Wall -Wextra -Wpedantic` and no warnings.
11. Each function does one job and read-only functions use `const`.
12. Names are meaningful and the code is consistently indented.
13. Private helpers are `static`.

## Reflection questions

1. Which part of the project was hardest, and what helped?
2. Which two memory bugs from module 14 did your design prevent, and how?
3. If the book had a million contacts, which function would you improve first?
4. What would change if the data had to be shared between two programs?

## Sample answers

1. Common answers are the safe `realloc` pattern and the file loading code; the list of functions and the test plan help.
2. For example a leak (one owner, `book_free` on every path) and a buffer overflow (length checks and `snprintf`).
3. `book_find`, which scans every contact; sorting the contacts and using binary search, or a hash table, would make it faster.
4. The binary or text file format must be documented and not depend on structure padding, and loading must treat the file as untrusted input.
'''

MODULES = [
    {
        "n": 14,
        "title": "Dynamic Memory Allocation",
        "description": "Allocate and release heap memory with malloc, calloc, realloc and free, and learn the memory bugs that C programmers must avoid.",
        "learn": [L("malloc, calloc and free", 40, M14_L1), L("realloc, memory bugs and the tools that find them", 45, M14_L2)],
        "practice": L("Hands-on exercises: dynamic memory", 50, M14_EX),
        "check": L("Knowledge check: dynamic memory", 10, M14_QZ),
    },
    {
        "n": 15,
        "title": "File Handling",
        "description": "Read and write text and binary files, move around a file, and handle errors.",
        "learn": [L("Text files", 35, M15_L1), L("Binary files, seeking and error handling", 40, M15_L2)],
        "practice": L("Hands-on exercises: files", 45, M15_EX),
        "check": L("Knowledge check: files", 10, M15_QZ),
    },
    {
        "n": 16,
        "title": "Preprocessor and Header Files",
        "description": "Use the preprocessor, write safe macros, and organise a program into header and source files.",
        "learn": [L("The preprocessor and macros", 30, M16_L1), L("Header files and multi-file programs", 35, M16_L2)],
        "practice": L("Hands-on exercises: preprocessor and headers", 45, M16_EX),
        "check": L("Knowledge check: preprocessor and headers", 10, M16_QZ),
    },
    {
        "n": 17,
        "title": "Debugging and Practical Applications",
        "description": "Find and fix bugs with warnings, assertions, gdb and sanitizers, then design and build a complete Contact Book application.",
        "sections": (
            ("Debug, plan and build", "Debugging techniques, then the design and implementation of a complete program."),
            ("Extend", "Extension tasks that add features and practise new skills."),
            ("Review", "Check your work against a checklist and reflect on what you learned."),
        ),
        "learn": [
            L("Debugging techniques", 45, M17_L1),
            L("Project brief and design: Contact Book", 35, M17_L2),
            L("Build the Contact Book", 60, M17_L3),
        ],
        "practice": L("Extension tasks", 60, M17_EX),
        "check": L("Project review checklist", 20, M17_QZ),
    },
]
