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
