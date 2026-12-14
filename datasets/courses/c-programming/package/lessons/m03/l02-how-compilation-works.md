## Learning objectives

By the end of this lesson you will be able to:

- describe the four stages that turn source code into a program,
- run each stage separately with GCC,
- explain the difference between a compile error and a linker error,
- use the standard warning and debugging options.

## From source to program

![The stages from a C source file to a running program](../../files/img/compile-pipeline.png)

Compiling is really four steps, and `gcc` runs them all for you:

| Stage | Input | Output | What happens |
|-------|-------|--------|--------------|
| Preprocessing | `hello.c` | expanded source | `#include` and `#define` are processed, comments removed |
| Compilation | expanded source | assembly | the C code is translated and checked for errors |
| Assembly | assembly | `hello.o` (object file) | assembly becomes machine code |
| Linking | object files and libraries | `hello` | pieces are joined, and library code such as `printf` is added |

## Running the stages yourself

Use this program:

```c
#include <stdio.h>

int main(void) {
    printf("Stages\n");
    return 0;
}
```

```text
gcc -E hello.c -o hello.i      # preprocess only
gcc -S hello.c -o hello.s      # compile to assembly
gcc -c hello.c -o hello.o      # compile and assemble to an object file
gcc hello.o -o hello           # link
./hello
```

The last command prints:

```text
Stages
```

Open `hello.i` in your editor. It is several hundred lines long because the contents of `stdio.h` were pasted in, and your own code is at the very end.

## Compile errors and linker errors

A **compile error** means the compiler could not understand your code, for example a missing semicolon or an undeclared name. A **linker error** means every file compiled but a function that is used was never found, for example because it was misspelled in one place and defined in another:

```text
undefined reference to 'prnitf'
```

The message names the missing function. The fix is in the code or in the list of files you pass to the compiler, not in the syntax.

## Options you will use throughout

| Option | Purpose |
|--------|---------|
| `-std=c17` | select the language version |
| `-Wall -Wextra` | enable common warnings |
| `-Wpedantic` | warn about code outside the standard |
| `-g` | include debugging information for `gdb` |
| `-O0` | no optimisation, easiest to debug (the default) |
| `-O2` | optimise for speed |

A good default command for this course is:

```text
gcc -std=c17 -Wall -Wextra -Wpedantic -g -o program program.c
```

## Common mistakes

- **Mixing up `-c` and `-o`.** `-c` stops before linking; `-o` names the output.
- **Running a program that failed to compile.** If an old executable exists, it will run instead and confuse you.
- **Treating linker errors as syntax errors.** Look for a missing definition or a file missing from the command.

## Key points

- Source code is preprocessed, compiled, assembled and linked.
- Compile errors are about syntax and declarations; linker errors are about missing definitions.
- Compile with `-std=c17 -Wall -Wextra -g` while learning.
