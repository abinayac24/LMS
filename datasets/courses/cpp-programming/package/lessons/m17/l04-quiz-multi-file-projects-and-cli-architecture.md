## Learning objectives

- Check your understanding of headers, `#pragma once`, ODR, namespaces, CMake, and CLI design.

## Questions

**Q1.** *(Multiple choice (one answer))* What happens when two `.cpp` files both `#include` a header that contains `int helper(int x) { return x + 1; }` without `inline`?

- A. The compiler merges them automatically
- B. It compiles and runs faster
- C. The linker fails with a multiple definition (ODR) error
- D. The preprocessor removes the second copy

**Q2.** *(Multiple choice (one answer))* Why should `using namespace std;` NEVER appear at global scope inside a `.hpp` header file?

- A. It slows down runtime performance
- B. It forces namespace pollution on every .cpp file that includes the header
- C. It disables C++20 features
- D. It causes memory leaks

**Q3.** *(True or false)* An anonymous `namespace { ... }` inside a `.cpp` file gives its contents internal linkage private to that translation unit.

- True
- False

**Q4.** *(Fill in the blank)* Which CMake command defines an executable target from source files?

**Q5.** *(Short answer)* Why is separating core business logic from `std::cin`/`std::cout` valuable in CLI projects?

---

## Answer key

Try every question before reading this part.

**Q1.** C (The linker fails with a multiple definition (ODR) error)  
Each `.cpp` emits a strong definition of `helper`, causing a linker `multiple definition` ODR error.

**Q2.** B (It forces namespace pollution on every .cpp file that includes the header)  
Every `.cpp` file that includes the header inherits all `std` names globally, causing silent name clashes.

**Q3.** True  
Symbols inside an unnamed namespace cannot conflict with identically named helpers in other `.cpp` files.

**Q4.** add_executable  
`add_executable(name src1.cpp ...)` declares an executable binary target; `add_library` declares a library.

**Q5.** Pure domain functions accepting parameters and returning structs/values can be tested automatically without fragile terminal piping.  
It also allows reusing the same core library in a GUI, server, or test suite.
