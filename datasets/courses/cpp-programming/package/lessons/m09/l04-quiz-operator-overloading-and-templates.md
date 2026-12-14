## Learning objectives

- Verify your understanding of operator overloading rules, C++20 `<=>`, templates, and concepts.

## Questions

**Q1.** *(Multiple choice (one answer))* What return type should `operator<<` for stream output have?

- A. void
- B. std::ostream by value
- C. std::ostream&
- D. bool

**Q2.** *(Multiple choice (one answer))* Where should template definitions normally be placed in multi-file C++ projects?

- A. Only in main.cpp
- B. In header (.hpp) files
- C. Only in compiled .o files
- D. Inside static libraries only

**Q3.** *(True or false)* Writing `auto operator<=>(const Point&) const = default;` automatically provides `==`, `!=`, `<`, `<=`, `>`, and `>=` in C++20.

- True
- False

**Q4.** *(Fill in the blank)* Which C++20 header provides standard concepts such as `std::integral` and `std::totally_ordered`?

**Q5.** *(Short answer)* Why does calling `max_val(3, 4.5)` on `template <typename T> T max_val(T a, T b)` fail to compile?

**Q6.** *(Multiple choice (one answer))* Which operator is best implemented as a member function that modifies `*this` and returns `*this` by reference?

- A. operator<<
- B. operator+=
- C. operator+
- D. operator==

**Q7.** *(True or false)* Templates incur runtime virtual-table dispatch overhead on every call just like `virtual` member functions.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** C (std::ostream&)  
Returning `std::ostream&` lets callers chain `std::cout << a << b << '\n';`.

**Q2.** B (In header (.hpp) files)  
The compiler needs the full template definition at each instantiation site, so templates usually live in header files.

**Q3.** True  
Defaulting `<=>` instructs the compiler to synthesize `==` as well as all four ordering operators.

**Q4.** <concepts>  
Standard library concepts live in `<concepts>`.

**Q5.** Template type deduction finds conflicting types (`int` for `a` and `double` for `b`) and does not perform implicit conversions to unify `T`.  
Specify `max_val<double>(3, 4.5)` explicitly or use two template parameters.

**Q6.** B (operator+=)  
Compound assignment (`+=`, `-=`) mutates the left operand and returns `T&` (`*this`); binary `+` can then be written as a non-member reusing `+=`.

**Q7.** False  
Templates are instantiated at compile time for each concrete type, giving static dispatch with zero virtual-call overhead.
