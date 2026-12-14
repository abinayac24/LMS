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
