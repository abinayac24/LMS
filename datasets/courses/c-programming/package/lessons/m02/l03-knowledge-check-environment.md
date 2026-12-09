## Questions

1. What are the two tools you need to write C programs?
2. Name two compilers that can compile this course's examples.
3. What does the option `-o hello` do?
4. Why should you use `-Wall -Wextra` every time?
5. An error is reported on line 8, but line 8 looks correct. Where should you look?
6. You changed `hello.c`, but running `./hello` shows the old output. What did you forget?

## Answers

1. A compiler and a plain-text editor (or an editor with C support).
2. GCC and Clang.
3. It names the output program `hello` instead of the default.
4. They enable warnings that catch many likely mistakes before the program runs.
5. On the line before it, for example a missing semicolon.
6. To compile again after the change.
