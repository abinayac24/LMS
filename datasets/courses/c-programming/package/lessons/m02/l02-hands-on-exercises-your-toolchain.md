## Exercises

### Exercise 1: check your tools
Run the version command for your compiler and write down the version number it reports.

### Exercise 2: compile and run
Create `welcome.c` that prints `Welcome to C-101`. Compile it with `-std=c17 -Wall -Wextra` and run it.

### Exercise 3: provoke and read an error
Remove the closing quote from the string in your program and compile. Write down the file, line and message. Put the quote back and compile again.

### Exercise 4: a warning
Compile this program. What does the compiler say, and why?

```c
#include <stdio.h>

int main(void) {
    int unused = 5;
    printf("Done\n");
    return 0;
}
```

## Worked solutions

**Exercise 1.** For example `gcc (Ubuntu 13.2.0-23ubuntu4) 13.2.0`. Any version from GCC 9 upwards or a recent Clang supports C17.

**Exercise 2.**

```c
#include <stdio.h>

int main(void) {
    printf("Welcome to C-101\n");
    return 0;
}
```

```text
gcc -std=c17 -Wall -Wextra -o welcome welcome.c
./welcome
```

**Exercise 3.** The compiler reports a missing terminating quote, with the line number of the `printf`. A missing quote typically produces more than one message; fix the first and recompile.

**Exercise 4.** With `-Wall` GCC reports `warning: unused variable 'unused'`. The variable is declared and never used, which is usually a sign of a leftover or a mistake. The program still runs and prints `Done`.
