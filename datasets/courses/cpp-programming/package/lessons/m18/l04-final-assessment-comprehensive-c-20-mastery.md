## Learning objectives

By the end of this final assessment you will be able to:

- demonstrate comprehensive mastery across core syntax, memory safety, OOP, templates, STL, exceptions, RAII, concurrency, and C++20 features,
- verify readiness for real-world C++ development and technical interviews.

## Assessment instructions

Attempt every question without consulting reference documentation first, then verify your reasoning against the answer key explanations below.

## Questions

**Q1.** *(Multiple choice (one answer))* Which parameter type should a function accept when it only reads a caller's `std::string` or string literal without copying?

- A. std::string
- B. std::string&
- C. std::string_view
- D. const char* only

**Q2.** *(Multiple choice (one answer))* What happens when a derived object is deleted through a `Base*` whose class lacks a `virtual` destructor?

- A. Derived destructor runs automatically anyway
- B. Undefined behaviour and Derived destructor is skipped
- C. A compile error always occurs
- D. Memory is freed by garbage collection

**Q3.** *(Multiple choice (one answer))* Which smart pointer breaks parent-child reference cycles among `std::shared_ptr` nodes?

- A. std::unique_ptr
- B. std::auto_ptr
- C. std::shared_ptr
- D. std::weak_ptr

**Q4.** *(Multiple choice (one answer))* Which STL container guarantees $O(1)$ average lookup by key when sorted order is NOT needed?

- A. std::unordered_map
- B. std::map
- C. std::vector
- D. std::deque

**Q5.** *(True or false)* Writing `return std::move(local_obj);` for a local variable returned by value improves performance over `return local_obj;`.

- True
- False

**Q6.** *(True or false)* A `std::jthread` in C++20 joins automatically in its destructor when leaving scope.

- True
- False

**Q7.** *(Predict the output)* What does this C++20 snippet output?

```cpp
std::vector<int> v{1, 2, 3, 4};
for (int x : v | std::views::filter([](int n){ return n % 2 == 0; })
               | std::views::transform([](int n){ return n * 2; })) {
    std::cout << x << ' ';
}
```

**Q8.** *(Fill in the blank)* Which C++20 operator lets you generate all six comparison operators (`==, !=, <, <=, >, >=`) with `= default`?

**Q9.** *(Short answer)* Explain why `std::accumulate(v.begin(), v.end(), 0)` on a `std::vector<double>` produces an inaccurate sum and how to fix it.

**Q10.** *(Short answer)* State the difference between the Rule of Zero and the Rule of Five.

---

## Answer key

Try every question before reading this part.

**Q1.** C (std::string_view)  
`std::string_view` borrows a pointer + length for literals, `std::string`, and substrings with zero heap allocation.

**Q2.** B (Undefined behaviour and Derived destructor is skipped)  
Only `~Base()` runs and the derived destructor is skipped, causing undefined behaviour and resource leaks.

**Q3.** D (std::weak_ptr)  
`std::weak_ptr` observes a `shared_ptr`-managed object without incrementing the strong reference count.

**Q4.** A (std::unordered_map)  
`std::unordered_map` uses a hash table with $O(1)$ average lookup.

**Q5.** False  
Explicit `std::move` on a local return blocks copy elision (NRVO); plain `return local_obj;` is optimal.

**Q6.** True  
`std::jthread` fixes `std::thread`'s `std::terminate()` pitfall by joining automatically on destruction.

**Q7.** 1  
`std::views::filter` keeps `2, 4` and `std::views::transform` doubles them to `4 8`.

**Q8.** <=>  
The three-way comparison (spaceship) operator `<=>` defaulted in a class synthesizes all relational and equality comparisons.

**Q9.** Passing integer `0` deduces the accumulator type as `int`, truncating every `double` element on addition; pass `0.0` instead.  
Always match the accumulator seed type to the desired precision.

**Q10.** Rule of Zero composes standard RAII members (`vector`, `string`, `unique_ptr`) and writes no custom destructor or copy/move ops; Rule of Five explicitly defines or `= default`/`= delete` all five special members when managing a raw resource directly.  
Prefer the Rule of Zero wherever possible.
