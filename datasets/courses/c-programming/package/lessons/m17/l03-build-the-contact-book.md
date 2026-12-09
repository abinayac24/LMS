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
