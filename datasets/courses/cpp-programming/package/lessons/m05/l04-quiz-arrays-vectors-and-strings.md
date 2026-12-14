## Learning objectives

- Check your understanding of `std::array`, `std::vector`, `std::string`, and `std::string_view`.

## Questions

**Q1.** *(Multiple choice (one answer))* Which container stores elements contiguously and can grow dynamically at runtime?

- A. std::array<int, 10>
- B. std::vector<int>
- C. Raw int a[10]
- D. std::string_view

**Q2.** *(Multiple choice (one answer))* What is the key difference between `v[i]` and `v.at(i)` on a `std::vector`?

- A. v[i] is read-only
- B. v.at(i) automatically resizes the vector
- C. v.at(i) performs bounds checking and throws on invalid index
- D. There is no difference

**Q3.** *(True or false)* Calling `v.reserve(100)` changes `v.size()` to 100.

- True
- False

**Q4.** *(Predict the output)* What does this snippet print?

```cpp
std::string s = "cpp";
std::cout << (s.find('z') == std::string::npos);
```

**Q5.** *(Short answer)* Why should you never return a `std::string_view` pointing to a local `std::string` created inside the function?

**Q6.** *(Find the bug)* What subtle bug occurs when calling `std::tolower(ch)` directly on a `char` without casting?

**Q7.** *(Fill in the blank)* Which C++20 `std::string` method tests whether a filename ends with `".cpp"` without allocating a substring?

---

## Answer key

Try every question before reading this part.

**Q1.** B (std::vector<int>)  
`std::vector` manages a contiguous dynamic buffer on the heap; `std::array` has a fixed compile-time size.

**Q2.** C (v.at(i) performs bounds checking and throws on invalid index)  
`at(i)` checks bounds and throws `std::out_of_range` when `i >= v.size()`, whereas `v[i]` does not check bounds.

**Q3.** False  
`reserve(100)` only allocates storage capacity; `size()` stays unchanged until elements are inserted or `resize()` is called.

**Q4.** 0  
`find` returns `std::string::npos` because `'z'` is not in `"cpp"`.

**Q5.** The local `std::string` is destroyed when the function exits, leaving the returned `std::string_view` dangling.  
`std::string_view` does not own memory; it only borrows a pointer and length.

**Q6.** 1  
Standard `<cctype>` functions expect `unsigned char` (or `EOF`); negative signed `char` values cause undefined behaviour.

**Q7.** ends_with  
`s.ends_with(".cpp")` performs a direct suffix comparison in C++20.
