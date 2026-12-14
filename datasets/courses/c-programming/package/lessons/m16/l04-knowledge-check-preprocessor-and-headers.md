## Questions

1. What does the preprocessor do, and when?
2. What is the difference between `#include <x.h>` and `#include "x.h"`?
3. Why is `#define SQUARE(x) x * x` dangerous?
4. What does an include guard prevent?
5. What goes in a header file and what goes in a source file?
6. What does `static` mean on a file-level function?

## Answers

1. It processes lines starting with `#` (inserting files, replacing macros, selecting code) as text, before the compiler runs.
2. Angle brackets search the system header folders; quotes search the current folder first.
3. The argument is substituted as text without brackets, so `SQUARE(1 + 2)` becomes `1 + 2 * 1 + 2`.
4. The same header being processed twice in one source file, which would repeat its declarations.
5. A header holds the interface (prototypes, types, constants); a source file holds the implementation (function bodies, variable definitions).
6. The function is visible only within that file.
