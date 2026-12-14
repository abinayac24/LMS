from h import L, C, Q, A, M
from links import links

overview = L("Course Overview and Prerequisites", 25, r"""
## Learning objectives

By the end of this lesson you will be able to:

- describe what C++ is and where it is used today,
- explain the difference between a compiled language and an interpreted one,
- name the parts of the C++ toolchain (editor, compiler, linker, standard library),
- understand how this course is organised and what you need before you start.

## What C++ is

C++ is a general-purpose, compiled, statically typed programming language. It started in 1979 as "C with Classes", an extension of the C language that added user-defined types with behaviour. Since then it has grown into a language that supports several styles of programming at once:

- **procedural** code (functions working on data, like C),
- **object-oriented** code (classes, inheritance, virtual functions),
- **generic** code (templates that work for any type),
- **functional** touches (lambdas, algorithms that take functions as arguments).

The language is defined by an international standard published by ISO. Each new edition has a year-based name: C++98, C++03, C++11, C++14, C++17, C++20 and C++23. C++11 was such a large change that code written in its style is often called **modern C++**. This course teaches modern C++ from the very first lesson and compiles every example with the C++20 standard.

## Where C++ is used

C++ is chosen when a program must be fast, must use memory predictably, or must talk closely to hardware while still being organised into large, maintainable components.

| Area | Examples |
|---|---|
| Games and graphics | game engines, physics simulations, rendering pipelines |
| Systems software | browsers, database engines, compilers, operating-system components |
| Finance | low-latency trading systems, pricing engines |
| Embedded and automotive | car control units, robotics, medical devices |
| Science and AI infrastructure | numerical libraries, the cores of machine-learning frameworks |
| Desktop applications | office suites, creative tools, IDEs |

## Compiled, not interpreted

A C++ program is plain text in files such as `main.cpp`. You cannot run that text directly. A **compiler** translates it into machine code for your processor, and a **linker** joins your code with the parts of the standard library you used, producing an **executable** file. You then run the executable.

```text
main.cpp  --(compiler)-->  main.o  --(linker + standard library)-->  main / main.exe
```

Consequences you will notice throughout the course:

- Many mistakes are caught **before** the program runs, as compile errors. Read them carefully; they point to the file and line.
- Every variable has a type that is fixed at compile time. You cannot store text in a variable declared as a number.
- The resulting program runs without the compiler. You can copy the executable to a similar machine and run it.
- Some mistakes are **not** caught by the compiler and lead to *undefined behaviour* at run time (reading outside an array, using memory after freeing it). Modern C++ gives you tools such as `std::vector`, references and smart pointers that make these mistakes much rarer, and this course uses them by default.

## The toolchain

| Part | What it does | Examples |
|---|---|---|
| Editor or IDE | where you write code | VS Code, Visual Studio, CLion, Xcode |
| Compiler | turns `.cpp` files into object code | GCC (`g++`), Clang (`clang++`), Microsoft Visual C++ (`cl`) |
| Linker | combines object files and libraries into an executable | usually invoked by the compiler driver |
| Standard library | containers, strings, input/output, algorithms, threads | `<vector>`, `<string>`, `<iostream>` ... |
| Build system | runs the compiler for many files in the right order | CMake, Make, Ninja, MSBuild |
| Debugger | runs the program step by step | GDB, LLDB, the Visual Studio debugger |

You will install a compiler in the next lesson. All three major compilers are free and support C++20 well.

## Prerequisites

You do **not** need to know another programming language. You need:

- a computer running Windows 10/11, macOS 12 or later, or a current Linux distribution,
- permission to install software (or an administrator who installs the compiler for you),
- comfort with files and folders and with opening a terminal (Command Prompt, PowerShell, Terminal app),
- roughly 60 hours spread over several weeks. Programming is a skill that grows with practice, so short daily sessions work better than one long weekend.

If you already know C, you will move quickly through the first modules, but please do not skip them: idiomatic C++ differs from C in important ways (`std::string` instead of `char` arrays, references instead of many pointers, `std::vector` instead of `malloc`).

## How this course is organised

The course has 18 modules in five stages.

| Stage | Modules | Focus |
|---|---|---|
| Beginner | 1-5 | toolchain, types, operators, control flow, functions, vectors and strings |
| Intermediate | 6-9 | references and pointers, classes, inheritance and polymorphism, operator overloading, templates |
| Advanced | 10-15 | STL containers, iterators, algorithms, lambdas, exceptions, files, smart pointers, move semantics, RAII, modern features, concurrency |
| Practical projects | 16-17 | data structures and algorithms, real-world projects, testing and debugging |
| Industry readiness | 18 | capstone project and final assessment |

Every module follows the same pattern:

1. **Concepts**: two to four lessons with explanations and complete runnable examples. Each example shows the exact output it produces, followed by a line-by-line explanation.
2. **Practice**: graded exercises (beginner, intermediate, advanced), a debugging task and a real-world scenario, with solutions.
3. **Assessment**: a quiz with an answer key and a graded assignment with a rubric and a reference solution.

Each module also has a downloadable text file with the source code of every example in it. The lesson "Running the Course Examples and CMake Basics" shows how to use it.

## How to study

- **Type the examples yourself** instead of copying them. Your fingers learn syntax faster than your eyes.
- **Predict the output before you run** a program. When the result surprises you, you have found something worth understanding.
- **Change one thing at a time** in a working example and observe what happens.
- **Read compiler messages from the first one down.** Later errors are often consequences of the first.
- **Attempt every exercise before reading its solution.** Solutions are there to check your work and to show an alternative approach.

## Common mistakes

- **Learning from very old material.** Code that uses `char*` for all text, manual `new`/`delete` everywhere or `#include <iostream.h>` reflects pre-2011 habits. It still compiles in many cases, but it is not how C++ is written today.
- **Treating warnings as noise.** Warnings often reveal real bugs. In this course every example compiles with `-Wall -Wextra` without a single warning, and your own code should too.
- **Skipping the fundamentals to get to "the interesting parts".** Templates, smart pointers and concurrency all depend on a solid understanding of types, references and object lifetime.
- **Confusing C++ with C# or Java.** They share some syntax, but C++ has no garbage collector, has value semantics by default, and compiles to native code.

## Key points

- C++ is a compiled, statically typed, multi-paradigm language standardised by ISO.
- Source code goes through a compiler and linker to become an executable.
- The course uses modern C++ (C++20) and the standard library only.
- Each module has concepts, practice and assessment; every example is complete and shows its exact output.
""", links=links("isocpp", "guidelines", "v:fcc"))

install = L("Installing a C++ Toolchain on Windows, macOS and Linux", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- install a C++20-capable compiler on Windows, macOS or Linux from official sources,
- install Visual Studio Code with the official C/C++ extension,
- verify the installation from a terminal,
- know which compiler command to use on your system.

## Choose your path

You need one compiler. Pick the row for your operating system. All options are free.

| System | Recommended compiler | Official source |
|---|---|---|
| Windows | Microsoft Visual C++ (MSVC) via Visual Studio Community, or GCC via MSYS2 | visualstudio.microsoft.com, msys2.org |
| macOS | Apple Clang via the Xcode Command Line Tools | Apple (installed by `xcode-select`) |
| Linux | GCC (`g++`) or Clang from the distribution's package manager | your distribution's repositories |

Only install software from the vendor or your operating system's package manager. Avoid "compiler bundle" downloads from unknown websites.

## Windows option A: Visual Studio Community (MSVC)

1. Download **Visual Studio Community** from the official Microsoft site (link at the end of this lesson). Visual Studio is the full IDE; it is different from Visual Studio Code.
2. In the installer select the workload **Desktop development with C++**. Keep the default components (MSVC compiler, Windows SDK, CMake tools).
3. After installation open **Developer PowerShell for VS** (or Developer Command Prompt) from the Start menu. A normal terminal does not know where `cl.exe` is.
4. Verify:

```text
cl
```

You should see a line starting with `Microsoft (R) C/C++ Optimizing Compiler Version`. To compile a file with C++20:

```text
cl /std:c++20 /EHsc /W4 main.cpp
main.exe
```

`/EHsc` enables standard C++ exception handling, `/W4` turns on a high warning level.

## Windows option B: GCC through MSYS2

1. Download the installer from msys2.org and run it with the default folder (`C:\msys64`).
2. Open the **MSYS2 UCRT64** terminal from the Start menu and install the compiler:

```text
pacman -S --needed mingw-w64-ucrt-x86_64-gcc
```

3. Add `C:\msys64\ucrt64\bin` to your Windows `Path` environment variable (Settings, System, About, Advanced system settings, Environment Variables). Open a **new** PowerShell window afterwards.
4. Verify with `g++ --version`.

## macOS: Clang from the Command Line Tools

Open the Terminal app and run:

```text
xcode-select --install
```

A dialog asks to install the command line developer tools; accept it. You do not need the full Xcode app for this course. Verify:

```text
clang++ --version
```

On macOS the command `g++` also exists, but it is an alias for Apple Clang. Compile with `clang++ -std=c++20 -Wall -Wextra main.cpp -o main`.

## Linux: GCC from the package manager

| Distribution | Command |
|---|---|
| Ubuntu, Debian, Linux Mint | `sudo apt update && sudo apt install build-essential gdb cmake` |
| Fedora | `sudo dnf install gcc-c++ gdb cmake` |
| Arch Linux | `sudo pacman -S base-devel gdb cmake` |

Verify with `g++ --version`. GCC 11 or newer handles everything in this course; GCC 13 is used to verify the examples.

## Visual Studio Code (all systems)

VS Code is a free editor from Microsoft. It does not include a compiler; it uses the one you just installed.

1. Install VS Code from code.visualstudio.com.
2. Open the Extensions view and install **C/C++** published by Microsoft. Optionally install **CMake Tools** (also Microsoft).
3. Open a folder for your course work (File, Open Folder). Keep one folder per module.
4. Open the integrated terminal (View, Terminal). You will compile from there in this course, because knowing the commands makes you independent of any IDE.

Other good IDEs are CLion (JetBrains), Visual Studio and Xcode. The C++ you write is the same in all of them.

## Checking that everything works

Create a folder `cpp-course`, and inside it a file `check.cpp` with this program (you do not need to understand it yet):

```cpp
#include <iostream>

int main() {
    std::cout << "Compiler works, C++ standard: " << __cplusplus << '\n';
}
```

Compile and run with the command for your compiler:

| Compiler | Compile | Run |
|---|---|---|
| GCC | `g++ -std=c++20 -Wall -Wextra check.cpp -o check` | `./check` (Windows: `.\check.exe`) |
| Clang | `clang++ -std=c++20 -Wall -Wextra check.cpp -o check` | `./check` |
| MSVC | `cl /std:c++20 /EHsc /W4 /Zc:__cplusplus check.cpp` | `check.exe` |

The number printed for C++20 is `202002`. If you see a smaller number such as `201703`, the `-std=c++20` (or `/std:c++20`) option was not applied.

## Understanding the compile command

```text
g++ -std=c++20 -Wall -Wextra check.cpp -o check
```

| Part | Meaning |
|---|---|
| `g++` | the GCC C++ compiler driver (compiles and links) |
| `-std=c++20` | use the C++20 language standard |
| `-Wall -Wextra` | enable the common and the extra warnings |
| `check.cpp` | the source file to compile |
| `-o check` | name of the output executable (default is `a.out` or `a.exe`) |

Useful additional options: `-g` adds debug information for a debugger, `-O2` optimises the program for speed, `-Werror` turns warnings into errors (good for discipline), and `-fsanitize=address,undefined` (GCC/Clang on Linux and macOS) adds run-time checks that catch many memory errors.

## Common mistakes

- **Installing VS Code and expecting it to compile.** It is an editor; install a compiler too.
- **Using a normal Command Prompt for MSVC.** Use the Developer PowerShell or Developer Command Prompt, which sets the environment variables `cl` needs.
- **Forgetting to open a new terminal after changing `Path`.** Existing terminals keep the old value.
- **Missing `-std=c++20`.** Older default standards reject features such as designated initialisers, `std::span` or concepts with confusing errors.
- **Spaces or non-ASCII characters in folder names** occasionally confuse older tools. A simple path like `C:\dev\cpp-course` avoids trouble.
- **Running the source file instead of the executable**, e.g. typing `check.cpp` in the terminal. Run `./check`.

## Key points

- Install one compiler from an official source: MSVC or MSYS2 GCC on Windows, Clang on macOS, GCC on Linux.
- VS Code plus the Microsoft C/C++ extension is a good editor on all systems.
- Always compile with the C++20 standard and warnings enabled.
- Verify the setup with a tiny program before starting the course.
""", links=links("vs_community", "msvc_install", "msys2", "vscode_cpp", "vscode_mingw", "vscode_mac", "vscode_linux", "gcc", "clang", "xcode"))

first = L("Your First C++ Program", 35, r"""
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
""", code=[
    C("Hello, World", r"""
#include <iostream>

int main() {
    std::cout << "Hello, World!\n";
    return 0;
}
""", "Hello, World!", r"""
- `#include <iostream>` copies in the declarations of the standard input/output streams, including `std::cout`. Lines starting with `#` are handled by the **preprocessor** before compilation.
- `int main()` declares the function `main`, which takes no arguments and returns an `int`.
- `{` opens the body of `main`.
- `std::cout << "Hello, World!\n";` sends the string to standard output. `\n` inside the string is an escape sequence for a newline.
- `return 0;` ends `main` with exit status 0 (success). In `main` only, you may omit it; reaching the closing brace returns 0 automatically.
- `}` closes the body.
""", file="hello.cpp"),
    C("Printing several values", r"""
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
""", "Course: C++ Programming\nModules: 18\nHours: 60, lessons per module: 6\nMinutes of study: 3600\nTab\tseparated\tcolumns\nA quote: \"C++\" and a backslash: \\\n", r"""
- Each `<<` appends one value; strings, characters and integers can be mixed freely.
- `60 * 60` is computed first (3600) and the result is printed.
- `\t` is a tab character, `\"` prints a double quote inside a string literal and `\\` prints one backslash.
- `main` has no `return 0;`: falling off the end of `main` returns 0.
"""),
    C("What a compile error looks like", r"""
#include <iostream>

int main() {
    std::cout << "Missing semicolon"
    return 0;
}
""", r"""
main.cpp: In function 'int main()':
main.cpp:4:37: error: expected ';' before 'return'
""", r"""
This program is **meant to fail**: the course verifies that it does not compile. The expected output lists the key lines of GCC's message (the real message also repeats the source line with a caret). The compiler expected a `;` at the end of line 4 and only noticed when it met `return` on the next line. Add the semicolon after `"Missing semicolon"` and the program compiles. Get used to reading the **file:line:column** prefix: it takes you straight to the problem.
""", expect_fail=True, check="lines"),
], links=links("main", "cout", "namespace", "v:mosh"))

examples = L("Running the Course Examples and CMake Basics", 35, r"""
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
""", code=[
    C("Command-line arguments and exit status", r"""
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
""", r"""
Arguments received: 2
1. Hello, Asha
2. Hello, Asha
3. Hello, Asha
""", r"""
- `int main(int argc, char* argv[])` is the second allowed form of `main`. `argv[0]` is the program name, `argv[1]` and `argv[2]` are `Asha` and `3`.
- When fewer than two arguments are given, the program prints a usage line and returns 1, so a script can detect the failure.
- `std::string name = argv[1];` copies the C-style text into a `std::string`.
- `std::stoi` ("string to int") converts text to an `int`; it throws an exception for text like `abc` (exceptions are Module 12).
- The `for` loop (Module 3) repeats the greeting `times` times; `++i` adds one to `i`.
""", args=["Asha", "3"]),
], links=links("cmake", "vscode_cpp"))

practice = L("Practice: First Programs", 40, r"""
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
""", code=[
    C("Solution 3: seconds in a week", r"""
#include <iostream>

int main() {
    std::cout << "Seconds in a week: " << 7 * 24 * 60 * 60 << '\n';
}
""", "Seconds in a week: 604800", r"""
The compiler multiplies the four integers (7 x 24 = 168 hours, x 60 = 10080 minutes, x 60 = 604800 seconds) and prints the result.
"""),
    C("Solution 6: numbered arguments", r"""
#include <iostream>

int main(int argc, char* argv[]) {
    std::cout << "Received " << argc - 1 << " argument(s)\n";
    for (int i = 1; i < argc; ++i) {
        std::cout << i << ": " << argv[i] << '\n';
    }
}
""", r"""
Received 3 argument(s)
1: red
2: green
3: blue
""", r"""
`argc` is 4 (program name plus three arguments), so the program reports 3. The loop starts at 1 to skip the program name. With no arguments it prints `Received 0 argument(s)` and the loop body never runs.
""", args=["red", "green", "blue"]),
])

quiz = L("Quiz: Getting Started with C++", 20, r"""
## Learning objectives

- Check your understanding of the toolchain, program structure and basic output.

Answer every question, then compare with the answer key at the end.
""", quiz=[
    Q("mcq", "Which tool joins object files and libraries into an executable?",
      2, "The compiler produces object code from each source file; the linker combines them with the libraries.",
      options=["The preprocessor", "The editor", "The linker", "The debugger"]),
    Q("truefalse", "VS Code includes a C++ compiler.", False,
      "VS Code is an editor. It uses an installed compiler such as g++, clang++ or cl."),
    Q("output", "What does this program print?", "Two lines: `Sum: 7` and then `Done`.",
      "Chained `<<` prints left to right; `3 + 4` is evaluated to 7. The newline characters end each line.",
      code="#include <iostream>\nint main() {\n    std::cout << \"Sum: \" << 3 + 4 << '\\n' << \"Done\\n\";\n}"),
    Q("multi", "Which of these are valid ways to write the start of `main`?", [0, 2],
      "`int main()` and `int main(int argc, char* argv[])` are the two standard forms. `void main()` is not valid C++, and `Main` is a different name.",
      options=["int main()", "void main()", "int main(int argc, char* argv[])", "int Main()"]),
    Q("fill", "The compiler option that selects the C++20 standard in GCC is `-std=______`.", "c++20",
      "`-std=c++20` (MSVC: `/std:c++20`)."),
    Q("debug", "Why does this fail to compile?", "`cout` is used without the `std::` prefix (and there is no using declaration), so the name is unknown.",
      "Standard library names live in namespace `std`; write `std::cout`.",
      code="#include <iostream>\nint main() {\n    cout << \"Hi\\n\";\n}"),
    Q("short", "What is the difference between `'\\n'` and `std::endl`?",
      "Both end the line; `std::endl` also flushes the output stream, which is slower.",
      "Prefer `'\\n'` unless the output must appear immediately (for example before a crash)."),
    Q("mcq", "A program compiles but the build fails with `undefined reference to greeting(...)`. What is the most likely cause?",
      1, "The declaration was found (so compiling worked) but the definition's object file was not linked.",
      options=["A missing semicolon", "The .cpp file that defines greeting was not part of the build", "A missing #include <iostream>", "The program returned 1"]),
    Q("truefalse", "Reaching the closing brace of `main` without a return statement returns 0.", True,
      "This rule applies only to `main`; other functions returning a value must return one."),
    Q("mcq", "In CMake, which command creates an executable target?", 3,
      "`add_executable(name sources...)` defines the target; `project` only names the project.",
      options=["project()", "set(CMAKE_CXX_STANDARD 20)", "target_compile_options()", "add_executable()"]),
])

assignment = L("Assignment: Course Welcome Card", 45, r"""
## Learning objectives

By the end of this assignment you will be able to:

- produce formatted multi-line console output that matches an exact specification,
- use escape sequences (`\"`, `\\`, `\n`) accurately inside C++ string literals,
- combine `const` variables and arithmetic expressions with chained `std::cout` statements,
- compile a standalone C++20 source file with strict compiler warnings enabled and zero warnings.

## Before you begin

Automated tests compare program output character by character, including spaces, punctuation, and line endings. Read every line of the specification carefully before writing `welcome.cpp`, and verify your output in a terminal before submitting. Keep your source file neatly formatted with a short header comment explaining what the program does.
""", assignment=A(
    "Course Welcome Card",
    r"""
Write a program `welcome.cpp` that prints a "welcome card" for a learner starting this course. The output must match the specification exactly, because automated graders compare text character by character. The learner's details are fixed in the program for now (input comes in Module 2).
""",
    [
        "Print a top and bottom border of exactly 32 `*` characters.",
        "Print the learner name `Ravi Kumar` and the course `CPP-101 C++ Programming`, each on a labelled line.",
        "Print the number of study hours per week (6) and the total weeks (10), and a line with the computed total hours (do the multiplication in code).",
        "Print one line containing a double-quoted motto and one line containing a Windows path with backslashes, using escape sequences.",
        "Compile without warnings using `-Wall -Wextra` and return 0 from main.",
    ],
    [("Output matches the specification exactly", 40), ("Computed value done in code, not typed", 15),
     ("Correct escape sequences", 15), ("Compiles without warnings", 15), ("Readable layout and a header comment", 15)],
    ["Build the border with a string literal of 32 asterisks; count carefully.",
     "Use `\\\"` for quotes and `\\\\` for each backslash inside string literals."],
    C("Welcome card reference solution", r"""
// Course welcome card - CPP-101 Module 1 assignment
#include <iostream>

int main() {
    const int hours_per_week = 6;
    const int weeks = 10;

    std::cout << "********************************\n";
    std::cout << "Learner: Ravi Kumar\n";
    std::cout << "Course:  CPP-101 C++ Programming\n";
    std::cout << "Hours per week: " << hours_per_week << '\n';
    std::cout << "Weeks: " << weeks << '\n';
    std::cout << "Total study hours: " << hours_per_week * weeks << '\n';
    std::cout << "Motto: \"Compile early, compile often\"\n";
    std::cout << "Work folder: C:\\dev\\cpp-course\n";
    std::cout << "********************************\n";
    return 0;
}
""", r"""
********************************
Learner: Ravi Kumar
Course:  CPP-101 C++ Programming
Hours per week: 6
Weeks: 10
Total study hours: 60
Motto: "Compile early, compile often"
Work folder: C:\dev\cpp-course
********************************
""", r"""
`const int` gives the two numbers names (constants are covered in Module 2), and the total is computed as `6 * 10`. Each backslash in the path is written as `\\` and the quotes of the motto as `\"`.
"""),
))

MODULE = M("Getting Started with C++",
           "What C++ is, installing a toolchain on Windows, macOS and Linux, the first program, building multi-file projects and CMake basics.",
           [overview, install, first, examples], [practice], [quiz, assignment],
           concepts_title="Getting started")
