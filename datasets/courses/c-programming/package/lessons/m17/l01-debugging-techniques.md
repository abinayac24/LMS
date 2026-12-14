## Learning objectives

By the end of this lesson you will be able to:

- classify a bug as a compile, link, run-time or logic error,
- use compiler warnings, `printf` tracing and `assert` to locate bugs,
- step through a program with `gdb`,
- use sanitizers to find memory errors,
- apply a repeatable debugging method.

## Four kinds of error

| Kind | Found by | Example |
|------|----------|---------|
| Compile error | the compiler | missing semicolon |
| Link error | the linker | `undefined reference to 'helper'` |
| Run-time error | the running program | crash, segmentation fault |
| Logic error | you, by checking results | the program runs but prints the wrong answer |

Logic errors and memory errors are the hardest because the program may not crash at all.

## A debugging method

1. **Reproduce** the problem with the smallest input that shows it.
2. **Read** the message or output carefully, from the first error down.
3. **Form a hypothesis** about the cause.
4. **Test** it by printing values, stepping or adding a check.
5. **Fix one thing** and run again.
6. **Keep a test** so that the bug cannot return unnoticed.

Change one thing at a time, and do not guess at random.

## Let the compiler help

Compile with `-std=c17 -Wall -Wextra -Wpedantic -g`. Treat warnings as errors to fix. Many real bugs are only a warning away: uninitialised variables, wrong format specifiers, unused results, missing `return`, assignment inside a condition.

## Tracing with printf

Printing intermediate values shows where reality leaves your expectation. Print to `stderr` so that the trace does not mix with normal output.

```c
#include <stdio.h>

int sum_of_evens(const int *a, size_t n) {
    int total = 0;
    for (size_t i = 0; i < n; i++) {
        if (a[i] % 2 == 0) {
            total += a[i];
            fprintf(stderr, "trace: added a[%zu]=%d total=%d\n", i, a[i], total);
        }
    }
    return total;
}

int main(void) {
    int data[] = {3, 8, 5, 6, 7};
    printf("Sum of evens: %d\n", sum_of_evens(data, 5));
    return 0;
}
```

```text
trace: added a[1]=8 total=8
trace: added a[3]=6 total=14
Sum of evens: 14
```

Remove the trace afterwards, or put it between `#ifdef DEBUG` lines.

## assert: check your own assumptions

`assert(condition)` from `<assert.h>` stops the program with the file, line and condition if the condition is false. Use it for things that must be true if the code is correct (not for user input errors).

```c
#include <assert.h>
#include <stdio.h>

double average(const int *values, size_t n) {
    assert(values != NULL);
    assert(n > 0);
    long total = 0;
    for (size_t i = 0; i < n; i++) {
        total += values[i];
    }
    return (double)total / (double)n;
}

int main(void) {
    int v[] = {10, 20, 30};
    printf("Average: %.1f\n", average(v, 3));
    return 0;
}
```

```text
Average: 20.0
```

Calling `average(v, 0)` would stop with a message such as `Assertion 'n > 0' failed` instead of dividing by zero. Compiling with `-DNDEBUG` removes the checks, so never put code with side effects inside an `assert`.

## Stepping with gdb

A debugger runs your program under your control. Compile with `-g`, then:

```text
gdb ./program
```

| Command | Effect |
|---------|--------|
| `break main` or `break file.c:25` | stop at a function or a line |
| `run` | start the program |
| `next` / `step` | run the next line / step into a function call |
| `print total` | show a variable; `print a[1]`, `print *p` also work |
| `backtrace` | show the chain of function calls |
| `watch total` | stop whenever `total` changes |
| `continue` | run until the next stop |
| `quit` | leave `gdb` |

After a crash, `run` followed by `backtrace` tells you which function and line failed and who called it. Visual Studio Code and other editors offer the same features with buttons.

## Sanitizers and Valgrind

Compile with `-fsanitize=address,undefined -g` to detect out-of-bounds access, use after free, leaks, signed overflow and more (module 14). The output of an out-of-bounds write looks like this (abbreviated; the wording and addresses differ between versions):

```text
ERROR: AddressSanitizer: stack-buffer-overflow ...
WRITE of size 4 at ...
    #0 0x... in main demo.c:6
```

The first stack line names the file and line of the bad access.

## A catalogue of common bugs

| Symptom | Likely cause |
|---------|--------------|
| Segmentation fault | `NULL` or dangling pointer, array index far out of range, stack overflow from endless recursion |
| Different output on each run | uninitialised variable or undefined behaviour |
| Correct on small input, wrong on large | integer overflow, fixed-size buffer too small |
| Loop runs one time too many or too few | off-by-one in the condition |
| String prints garbage after the text | missing terminator |
| Memory use keeps growing | leak |
| Output appears only at the end or is missing before a crash | output is buffered: end lines with `\n` or flush with `fflush(stdout)` |

## Common mistakes

- **Fixing symptoms.** Find the cause before changing code.
- **Changing several things at once.**
- **Ignoring a warning because the program "works".**
- **Debugging without `-g`**, so that the debugger shows no names or lines.
- **Leaving trace output in finished code.**

## Key points

- Reproduce, hypothesise, test, fix one thing.
- Warnings, tracing, `assert`, `gdb` and sanitizers each find different kinds of bug.
- A bug you have found deserves a test that would catch it again.
