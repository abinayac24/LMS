## Questions

1. What is the null terminator and why does every string need one?
2. How many bytes does `char s[] = "Hi";` occupy?
3. Why is `if (a == b)` wrong to compare two strings?
4. What is a buffer overflow?
5. Why is `strcpy(dest, src)` unsafe, and what do you use instead in this course?
6. Why is modifying a string literal a mistake?

## Answers

1. It is the character `'\0'` (value 0). String functions read until they find it; without it they read past the end.
2. Three: `H`, `i` and the terminator.
3. It compares the addresses of the arrays, not their contents. Use `strcmp(a, b) == 0`.
4. Writing more data into an array than it can hold, which overwrites neighbouring memory. It is undefined behaviour and a common security flaw.
5. It does not check the size of the destination. Use `snprintf`, or check lengths first.
6. Literals are stored in read-only memory, so writing to one is undefined behaviour and usually crashes.
