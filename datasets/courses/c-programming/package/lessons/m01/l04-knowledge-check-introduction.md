## Questions

1. Who created C, and what was it first used to write?
2. Name three kinds of software that are commonly written in C.
3. What does it mean that C is a *compiled* language?
4. Which version of the C standard does this course use?
5. In one sentence, what is undefined behaviour?
6. Why should you use `INT_MAX` from `limits.h` instead of typing `2147483647`?

## Answers

1. Dennis Ritchie, at Bell Labs in the early 1970s, to write the Unix operating system.
2. Any three of: operating system kernels, embedded firmware, databases, language runtimes, drivers, compilers.
3. A compiler translates the whole source file to machine code before the program runs, so the program runs directly on the processor.
4. C17 (selected with `-std=c17`); C11 also works.
5. Behaviour the standard does not define, so the program may crash, print nonsense or appear to work.
6. `INT_MAX` is correct on every system, including those where `int` is not 32 bits, and it says what the number means.
