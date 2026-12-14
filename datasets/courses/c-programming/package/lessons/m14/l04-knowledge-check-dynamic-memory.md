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
