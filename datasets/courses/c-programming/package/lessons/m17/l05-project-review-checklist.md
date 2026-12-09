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
