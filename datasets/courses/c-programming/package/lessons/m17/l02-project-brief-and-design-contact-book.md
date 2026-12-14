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
