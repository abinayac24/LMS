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
