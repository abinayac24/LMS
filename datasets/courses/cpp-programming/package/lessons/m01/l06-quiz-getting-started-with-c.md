## Learning objectives

- Check your understanding of the toolchain, program structure and basic output.

Answer every question, then compare with the answer key at the end.

## Questions

**Q1.** *(Multiple choice (one answer))* Which tool joins object files and libraries into an executable?

- A. The preprocessor
- B. The editor
- C. The linker
- D. The debugger

**Q2.** *(True or false)* VS Code includes a C++ compiler.

- True
- False

**Q3.** *(Predict the output)* What does this program print?

```cpp
#include <iostream>
int main() {
    std::cout << "Sum: " << 3 + 4 << '\n' << "Done\n";
}
```

**Q4.** *(Multiple choice (several answers))* Which of these are valid ways to write the start of `main`?

- A. int main()
- B. void main()
- C. int main(int argc, char* argv[])
- D. int Main()

**Q5.** *(Fill in the blank)* The compiler option that selects the C++20 standard in GCC is `-std=______`.

**Q6.** *(Find the bug)* Why does this fail to compile?

```cpp
#include <iostream>
int main() {
    cout << "Hi\n";
}
```

**Q7.** *(Short answer)* What is the difference between `'\n'` and `std::endl`?

**Q8.** *(Multiple choice (one answer))* A program compiles but the build fails with `undefined reference to greeting(...)`. What is the most likely cause?

- A. A missing semicolon
- B. The .cpp file that defines greeting was not part of the build
- C. A missing #include <iostream>
- D. The program returned 1

**Q9.** *(True or false)* Reaching the closing brace of `main` without a return statement returns 0.

- True
- False

**Q10.** *(Multiple choice (one answer))* In CMake, which command creates an executable target?

- A. project()
- B. set(CMAKE_CXX_STANDARD 20)
- C. target_compile_options()
- D. add_executable()

---

## Answer key

Try every question before reading this part.

**Q1.** C (The linker)  
The compiler produces object code from each source file; the linker combines them with the libraries.

**Q2.** False  
VS Code is an editor. It uses an installed compiler such as g++, clang++ or cl.

**Q3.** Two lines: `Sum: 7` and then `Done`.  
Chained `<<` prints left to right; `3 + 4` is evaluated to 7. The newline characters end each line.

**Q4.** A (int main()), C (int main(int argc, char* argv[]))  
`int main()` and `int main(int argc, char* argv[])` are the two standard forms. `void main()` is not valid C++, and `Main` is a different name.

**Q5.** c++20  
`-std=c++20` (MSVC: `/std:c++20`).

**Q6.** `cout` is used without the `std::` prefix (and there is no using declaration), so the name is unknown.  
Standard library names live in namespace `std`; write `std::cout`.

**Q7.** Both end the line; `std::endl` also flushes the output stream, which is slower.  
Prefer `'\n'` unless the output must appear immediately (for example before a crash).

**Q8.** B (The .cpp file that defines greeting was not part of the build)  
The declaration was found (so compiling worked) but the definition's object file was not linked.

**Q9.** True  
This rule applies only to `main`; other functions returning a value must return one.

**Q10.** D (add_executable())  
`add_executable(name sources...)` defines the target; `project` only names the project.
