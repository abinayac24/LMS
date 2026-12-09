## Exercises

### Exercise 1: add a comment
Add a block comment at the top of a program that states its purpose and your name, and a line comment before the `printf`. Check that the output does not change.

### Exercise 2: exit status
Write a program that prints `Finished` and returns `EXIT_SUCCESS`. Run it and display the exit status in your terminal.

### Exercise 3: the stages
Run the four commands from the lesson on your `hello.c`. How many lines does `hello.i` have? Is `hello.o` readable as text?

### Exercise 4: link error
Rename the call `printf` to `printff` in a copy of the program and compile. What is reported? Is it a compile error or a linker error?

## Worked solutions

**Exercise 1.**

```c
/* greeting.c - prints a greeting. Written by Asha. */
#include <stdio.h>

int main(void) {
    // Print the greeting.
    printf("Hello\n");
    return 0;
}
```

```text
Hello
```

**Exercise 2.**

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    printf("Finished\n");
    return EXIT_SUCCESS;
}
```

After `./program`, `echo $?` prints `0`.

**Exercise 3.** `hello.i` has several hundred lines on a typical system, and the exact count depends on the compiler version. `hello.o` is binary machine code, so a text editor shows unreadable characters; use `objdump -d hello.o` if you want to see it as assembly.

**Exercise 4.** GCC reports an implicit declaration of `printff` as a warning or error, depending on the version and standard (in C99 and later this is not allowed). It is a **compile** problem: the compiler has no declaration for the name. If the compiler accepted it, the linker would then report `undefined reference to printff`.
