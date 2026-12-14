## Learning objectives

By the end of this lesson you will be able to:

- use the downloadable source-code file of each module,
- compile a program that consists of several source files,
- explain the role of header files, declarations and the linker,
- write a minimal `CMakeLists.txt` and build a project with CMake.

## The source-code file of each module

The last lesson of every module has a downloadable resource called **Module N source code (all examples)**. It is a plain text file. Each example starts with a header line like:

```text
=== Hello, World [m01-l03-c1] hello.cpp ===
```

The part in brackets identifies the lesson and example; the last part, when present, is the file name to save it as (otherwise use `main.cpp`). To run an example:

1. Create a new folder for it, e.g. `m01-hello`.
2. Copy the code below the header line (up to the next `===` line) into a file with the shown name.
3. Compile with warnings and C++20: `g++ -std=c++20 -Wall -Wextra -pthread main.cpp -o main` (or the Clang/MSVC equivalent from the installation lesson).
4. Run `./main` and compare with the expected output in the lesson.

Some examples need a supporting file (for example a data file read by the program); it is listed right after the example as "supporting file" and must be saved in the same folder. Examples that read keyboard input show the input used for the run; type the same input to get the same output. Examples that take command-line arguments say which ones were used.

## Programs with several files

Real programs are split into files. Each `.cpp` file is compiled separately into an object file, and the linker joins them. For one file to call a function defined in another, it needs a **declaration** (the function's name, parameters and return type) without the body. Declarations are put in **header files** (`.h` or `.hpp`) that other files `#include`.

```text
greet.h      declares   std::string greeting(const std::string& name);
greet.cpp    defines    the body of greeting
main.cpp     includes greet.h and calls greeting
```

`greet.h`:

```cpp
#pragma once
#include <string>

std::string greeting(const std::string& name);
```

`greet.cpp`:

```cpp
#include "greet.h"

std::string greeting(const std::string& name) {
    return "Hello, " + name + "!";
}
```

`main.cpp`:

```cpp
#include <iostream>
#include "greet.h"

int main() {
    std::cout << greeting("Asha") << '\n';
}
```

Build both files in one command, or compile separately and link:

```text
g++ -std=c++20 -Wall -Wextra main.cpp greet.cpp -o app

g++ -std=c++20 -Wall -Wextra -c greet.cpp      # produces greet.o
g++ -std=c++20 -Wall -Wextra -c main.cpp       # produces main.o
g++ main.o greet.o -o app                      # link
```

- `#include "greet.h"` with quotes searches your project folder first; `#include <string>` with angle brackets searches the system/library folders.
- `#pragma once` prevents the header from being included twice in one file. The older equivalent is an *include guard* (`#ifndef GREET_H` / `#define GREET_H` / `#endif`).
- If you forget `greet.cpp` in the build, compilation succeeds but linking fails with `undefined reference to greeting(...)`. That is a **linker error**, not a compiler error.

## CMake basics

Typing compile commands works for a few files; for larger projects you use a build system. **CMake** is the most widely used one for C++. You describe *what* to build in `CMakeLists.txt`, and CMake generates the actual build files for your platform (Makefiles, Ninja files or a Visual Studio solution).

```cmake
cmake_minimum_required(VERSION 3.20)
project(Greeter LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(app main.cpp greet.cpp)

if(MSVC)
    target_compile_options(app PRIVATE /W4)
else()
    target_compile_options(app PRIVATE -Wall -Wextra)
endif()
```

Build from the project folder:

```text
cmake -S . -B build          # configure: generate build files into build/
cmake --build build          # compile and link
./build/app                  # run (Visual Studio generator: build\Debug\app.exe)
```

| Command | Meaning |
|---|---|
| `cmake_minimum_required` | oldest CMake version the file works with |
| `project` | project name and languages |
| `CMAKE_CXX_STANDARD` | the C++ standard to use for all targets |
| `add_executable(name files...)` | an executable target built from the listed sources |
| `target_compile_options` | extra compiler flags for one target |

Keep the `build/` folder out of version control: it is generated. On Windows CMake comes with the Visual Studio C++ workload (or from cmake.org); on macOS install it from cmake.org; on Linux from the package manager (installation lesson).

## A single-file program that takes arguments

The example below shows two more things you will use when running examples: command-line **arguments** passed to `main`, and the **exit status**. `argc` counts the arguments (the program name is the first one), and `argv` holds them as text. The course runs it as `./main Asha 3`.

## Common mistakes

- **Saving an example under the wrong name**, e.g. `main.cpp.txt` because the editor added `.txt`. Show file extensions in your file manager.
- **Forgetting a source file** in the compile command or in `add_executable`, which produces `undefined reference` linker errors.
- **Putting function bodies in a header that is included by several `.cpp` files**: the linker then reports `multiple definition`. Put bodies in `.cpp` files (or mark small functions `inline`).
- **Running CMake inside the source folder without `-B build`**, which scatters generated files among your sources.
- **Comparing output with trailing spaces in mind**: the expected outputs ignore trailing spaces, but every other character matters.

#### Example: Command-line arguments and exit status

```cpp
#include <iostream>
#include <string>

int main(int argc, char* argv[]) {
    if (argc < 3) {
        std::cout << "usage: main NAME TIMES\n";
        return 1;                       // non-zero: failure
    }
    std::string name = argv[1];
    int times = std::stoi(argv[2]);     // text "3" -> number 3
    std::cout << "Arguments received: " << argc - 1 << '\n';
    for (int i = 1; i <= times; ++i) {
        std::cout << i << ". Hello, " << name << '\n';
    }
    return 0;
}
```

Expected output:

```text
Arguments received: 2
1. Hello, Asha
2. Hello, Asha
3. Hello, Asha
```

- `int main(int argc, char* argv[])` is the second allowed form of `main`. `argv[0]` is the program name, `argv[1]` and `argv[2]` are `Asha` and `3`.
- When fewer than two arguments are given, the program prints a usage line and returns 1, so a script can detect the failure.
- `std::string name = argv[1];` copies the C-style text into a `std::string`.
- `std::stoi` ("string to int") converts text to an `int`; it throws an exception for text like `abc` (exceptions are Module 12).
- The `for` loop (Module 3) repeats the greeting `times` times; `++i` adds one to `i`.
