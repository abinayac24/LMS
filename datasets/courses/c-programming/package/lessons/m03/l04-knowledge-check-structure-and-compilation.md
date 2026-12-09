## Questions

1. What does the preprocessor do with `#include <stdio.h>`?
2. What is the exit status of a program that ends with `return 0;`?
3. List the four stages from source to executable in order.
4. What is the difference between a compile error and a linker error?
5. Which option adds information that `gdb` needs?
6. Why is `void main()` not recommended?

## Answers

1. It copies the contents of the header into the source before compilation.
2. 0, meaning success.
3. Preprocessing, compilation, assembly, linking.
4. A compile error means the compiler could not accept the code; a linker error means a function or variable that is used has no definition.
5. `-g`.
6. The standard form of `main` returns `int`, and a different form is not portable.
