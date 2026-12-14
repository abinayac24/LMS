## Questions

1. Which format specifier prints a `double`, and which prints a `size_t`?
2. What does `%-8s` do?
3. Why does `scanf` need `&age`?
4. Why is `gets` never used?
5. What does `strcspn(line, "\n")` return when `line` contains no newline?
6. Why is `printf(user_text)` dangerous?

## Answers

1. `%f` (with `%.2f` and so on to control decimals) and `%zu`.
2. It prints a string left-aligned in a field at least 8 characters wide.
3. It must store the value into the variable, so it needs the variable's address.
4. It has no way to limit how much it reads, so it can overflow the buffer. It was removed in C11.
5. The length of the string, so assigning `'\0'` there is harmless.
6. If the text contains `%` codes, `printf` reads arguments that were never passed, which can leak memory or crash the program.
