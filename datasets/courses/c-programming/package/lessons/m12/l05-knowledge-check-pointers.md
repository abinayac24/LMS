## Questions

1. What do `&x` and `*p` mean?
2. What is stored in a pointer?
3. Why does `swap(int *a, int *b)` work when `swap(int a, int b)` does not?
4. What does `p + 1` do when `p` is an `int *`?
5. Name the three classic pointer errors.
6. Why is returning `&local_variable` wrong?

## Answers

1. `&x` is the address of `x`; `*p` is the object `p` points to.
2. The address of another object (or `NULL`).
3. The pointers let the function reach the caller's variables; with plain `int` parameters it would only swap copies.
4. It yields the address of the next `int`, that is, `sizeof(int)` bytes further on.
5. An uninitialised pointer, a null pointer dereference and a dangling pointer.
6. The local variable stops existing when the function returns, so the pointer refers to memory that is no longer valid.
