## Learning objectives

By the end of this lesson you will be able to:

- write, compile and run a complete C++ program,
- explain every line of a "Hello, World" program,
- print text and numbers with `std::cout`,
- write comments and recognise a compile error.

## The smallest useful program

Every C++ program has exactly one function called `main`. When the operating system starts your program, it calls `main`. When `main` returns, the program ends, and the returned number becomes the program's **exit status** (0 means success).

The first example below is the classic first program. Look at its parts before reading the explanation.

## Output with std::cout

`std::cout` (character output) is the standard output stream, normally your terminal. The operator `<<` sends a value into the stream. You can chain several `<<` in one statement; they are processed from left to right.

```cpp
std::cout << "Total: " << 42 << '\n';
```

- Text in double quotes, such as `"Total: "`, is a **string literal**.
- A single character in single quotes, such as `'\n'`, is a **character literal**. `'\n'` is the newline character.
- Numbers are printed in their normal decimal form.

You will also see `std::endl` in other material. It prints a newline **and** flushes the stream, which is slower. Use `'\n'` unless you really need the flush.

## Namespaces and std::

The standard library puts its names into the **namespace** `std` to avoid clashes with your own names. You write the full name `std::cout` or `std::string`. Many tutorials write `using namespace std;` at the top so that `cout` works alone. In small exercise files it is harmless, but in real projects (and especially in header files) it can cause name clashes, so this course writes `std::` explicitly.

## Statements, blocks and whitespace

- A **statement** ends with a semicolon `;`.
- A **block** is a group of statements in braces `{ }`. A function body is a block.
- Spaces, tabs and newlines between tokens are ignored by the compiler. Indentation is for humans; use four spaces per level consistently.
- C++ is **case sensitive**: `Main`, `MAIN` and `main` are three different names.

## Comments

```cpp
// A line comment runs to the end of the line.

/* A block comment can
   span several lines. */
```

Use comments to explain *why* the code does something, not to repeat *what* it obviously does.

## Reading a compile error

The third example is deliberately broken: a semicolon is missing. Its output is the compiler's error message, so you can see what one looks like. GCC reports `file:line:column: error: message`, then shows the line with a caret `^` under the problem. Notice that the error is reported at the *next* token after the missing semicolon; the real mistake is often just before the place the compiler points to.

## Common mistakes

- **Forgetting `#include <iostream>`**: the compiler then says `'cout' is not a member of 'std'`.
- **Missing semicolons** after statements, or adding one after `int main()` before the brace.
- **Using curly "smart quotes"** copied from a word processor instead of straight `"` quotes.
- **Writing `cout >> "text"`**: output uses `<<`, input (later) uses `>>`.
- **Returning a non-zero value from `main` by accident**, which scripts and build tools interpret as failure.

#### Example: Hello, World

File: `hello.cpp`

```cpp
#include <iostream>

int main() {
    std::cout << "Hello, World!\n";
    return 0;
}
```

Expected output:

```text
Hello, World!
```

- `#include <iostream>` copies in the declarations of the standard input/output streams, including `std::cout`. Lines starting with `#` are handled by the **preprocessor** before compilation.
- `int main()` declares the function `main`, which takes no arguments and returns an `int`.
- `{` opens the body of `main`.
- `std::cout << "Hello, World!\n";` sends the string to standard output. `\n` inside the string is an escape sequence for a newline.
- `return 0;` ends `main` with exit status 0 (success). In `main` only, you may omit it; reaching the closing brace returns 0 automatically.
- `}` closes the body.

#### Example: Printing several values

```cpp
#include <iostream>

int main() {
    // Chained output: each << sends one more value
    std::cout << "Course: " << "C++ Programming" << '\n';
    std::cout << "Modules: " << 18 << '\n';
    std::cout << "Hours: " << 60 << ", lessons per module: " << 6 << '\n';

    /* Arithmetic is evaluated before printing */
    std::cout << "Minutes of study: " << 60 * 60 << '\n';
    std::cout << "Tab\tseparated\tcolumns\n";
    std::cout << "A quote: \"C++\" and a backslash: \\\n";
}
```

Expected output:

```text
Course: C++ Programming
Modules: 18
Hours: 60, lessons per module: 6
Minutes of study: 3600
Tab	separated	columns
A quote: "C++" and a backslash: \
```

- Each `<<` appends one value; strings, characters and integers can be mixed freely.
- `60 * 60` is computed first (3600) and the result is printed.
- `\t` is a tab character, `\"` prints a double quote inside a string literal and `\\` prints one backslash.
- `main` has no `return 0;`: falling off the end of `main` returns 0.

#### Example: What a compile error looks like

```cpp
#include <iostream>

int main() {
    std::cout << "Missing semicolon"
    return 0;
}
```

Expected output:

```text
main.cpp: In function 'int main()':
main.cpp:4:37: error: expected ';' before 'return'
```

This program is **meant to fail**: the course verifies that it does not compile. The expected output lists the key lines of GCC's message (the real message also repeats the source line with a caret). The compiler expected a `;` at the end of line 4 and only noticed when it met `return` on the next line. Add the semicolon after `"Missing semicolon"` and the program compiles. Get used to reading the **file:line:column** prefix: it takes you straight to the problem.
