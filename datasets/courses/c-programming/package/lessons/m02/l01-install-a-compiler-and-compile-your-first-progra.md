## Learning objectives

By the end of this lesson you will be able to:

- install a C compiler on Windows, macOS or Linux,
- check that the compiler works from the command line,
- choose a text editor for writing C,
- compile and run a first program and read a simple compiler error.

## What you need

Two things: a **compiler** that turns `.c` files into a program, and a **text editor** to write the files. The most widely used free compiler is **GCC** (the GNU Compiler Collection). **Clang** is a compatible alternative and the default on macOS. Everything in this course works with either.

## Install the compiler

| System | Typical way to install | Check |
|--------|------------------------|-------|
| Linux (Debian or Ubuntu) | `sudo apt install build-essential gdb` | `gcc --version` |
| Linux (Fedora) | `sudo dnf install gcc gdb make` | `gcc --version` |
| macOS | run `xcode-select --install` in a terminal | `clang --version` |
| Windows | install **MSYS2** from msys2.org, then in its terminal run `pacman -S mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-gdb` and add the `ucrt64\bin` folder to your `PATH` | `gcc --version` |

Windows users can alternatively use the **Windows Subsystem for Linux (WSL)** and follow the Ubuntu instructions. On macOS the command `gcc` is usually Clang under another name; this is fine.

Open a new terminal after installing and run the check command. It should print a version number. If it says the command is not found, the folder holding the compiler is not on your `PATH`.

## Choose an editor

Any plain-text editor works. **Visual Studio Code** with the Microsoft C/C++ extension is a popular choice because it highlights syntax and can run the debugger. Avoid word processors: they insert characters the compiler cannot read.

## Your first compile

Create a folder for the course, for example `c-course`, and a file `hello.c` inside it:

```c
#include <stdio.h>

int main(void) {
    printf("It works!\n");
    return 0;
}
```

In a terminal opened in that folder, compile and run it:

```text
gcc -std=c17 -Wall -Wextra -o hello hello.c
./hello
```

On Windows, run the program with `hello.exe` (or `.\hello.exe` in PowerShell). The output is:

```text
It works!
```

The options are:

| Option | Meaning |
|--------|---------|
| `-std=c17` | use the C17 standard |
| `-Wall -Wextra` | turn on the most useful warnings |
| `-o hello` | name the program `hello` |

## Reading a compiler message

If you delete the semicolon after the `printf` call and compile again, GCC reports something like:

```text
hello.c: In function 'main':
hello.c:5:29: error: expected ';' before 'return'
```

The message gives the **file**, the **line** and **column**, the kind (`error` or `warning`) and a description. The real mistake may be on the line before the one reported, as here. Always fix the first error first: later errors are often caused by it.

## Common mistakes

- **Editing the file but running the old program.** Compile again after every change.
- **Saving the file as `hello.c.txt`.** Some systems hide extensions. Check that the name really ends in `.c`.
- **Ignoring warnings.** A warning is the compiler telling you the code is probably wrong. This course always compiles with `-Wall -Wextra` and expects no warnings.

## Key points

- You need a compiler (GCC or Clang) and a plain-text editor.
- `gcc -std=c17 -Wall -Wextra -o name name.c` compiles; `./name` runs.
- Read errors from the first one down, and treat warnings as mistakes to fix.
