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
