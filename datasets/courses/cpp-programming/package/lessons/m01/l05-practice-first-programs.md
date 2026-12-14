## Learning objectives

- Write and run small output programs without looking at the examples.
- Read and fix compile errors.
- Organise a program into two files and build it.

## Beginner exercises

1. **Name banner.** Print your name framed by a line of `=` signs above and below, e.g.

```text
==========
Asha Rao
==========
```

2. **Escape sequences.** Print exactly: `Path: C:\courses\cpp` and on the next line `She said "hi"`.
3. **Arithmetic output.** Print the number of seconds in a week by letting the program compute `7 * 24 * 60 * 60`.

## Intermediate exercises

4. **Receipt.** Print a three-line shopping receipt with a tab between item and price, and a total line computed with `+`.
5. **Two-file greeting.** Split the "greeting" program from the CMake lesson into `greet.h`, `greet.cpp` and `main.cpp`. Build it once with a single `g++` command and once with CMake.

## Advanced exercise

6. **Arguments.** Write a program that prints how many arguments it received and then each argument on its own line, numbered from 1. Run it with `./main red green blue`. What does it print with no arguments?

## Debugging exercise

The following program has **four** mistakes. Find them before reading the answer.

```cpp
#include <iostream>

int Main() {
    std::cout << "Line one\n"
    std::cout << 'Line two\n';
    cout << "Line three\n";
}
```

**Answer.** (1) `Main` must be `main` (lower case), otherwise the linker reports an undefined reference to `main`. (2) The first output statement lacks a semicolon. (3) `'Line two\n'` uses single quotes, which are for one character; use double quotes. GCC warns about a multi-character constant and prints a number instead of text. (4) `cout` without `std::` is unknown because there is no `using` declaration.

## Real-world scenario

A small shop wants a program that prints its opening hours on a receipt printer. Write a program that prints a heading, the hours for weekdays and weekend in two aligned columns using `\t`, and a closing message. Keep it in one file and add a comment at the top with the author name and date; this habit matters in shared code.

## Solutions

The solutions for exercises 3 and 6 are below; exercise 6 runs with the arguments `red green blue`. The others follow directly from the lesson examples.

#### Example: Solution 3: seconds in a week

```cpp
#include <iostream>

int main() {
    std::cout << "Seconds in a week: " << 7 * 24 * 60 * 60 << '\n';
}
```

Expected output:

```text
Seconds in a week: 604800
```

The compiler multiplies the four integers (7 x 24 = 168 hours, x 60 = 10080 minutes, x 60 = 604800 seconds) and prints the result.

#### Example: Solution 6: numbered arguments

```cpp
#include <iostream>

int main(int argc, char* argv[]) {
    std::cout << "Received " << argc - 1 << " argument(s)\n";
    for (int i = 1; i < argc; ++i) {
        std::cout << i << ": " << argv[i] << '\n';
    }
}
```

Expected output:

```text
Received 3 argument(s)
1: red
2: green
3: blue
```

`argc` is 4 (program name plus three arguments), so the program reports 3. The loop starts at 1 to skip the program name. With no arguments it prints `Received 0 argument(s)` and the loop body never runs.
