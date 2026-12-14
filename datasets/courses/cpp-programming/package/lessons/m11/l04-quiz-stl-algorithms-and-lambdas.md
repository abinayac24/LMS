## Learning objectives

- Assess your grasp of `<algorithm>`, `<numeric>`, lambda captures, and `std::function`.

## Questions

**Q1.** *(Multiple choice (one answer))* What must you do before calling `std::unique` to remove all duplicates from a `std::vector`?

- A. Call reserve()
- B. Sort the vector first
- C. Convert to std::list
- D. Pass std::back_inserter

**Q2.** *(Multiple choice (one answer))* What does `[&x, y]` mean in a lambda capture list?

- A. x by reference, y by value
- B. x by value, y by reference
- C. Both by reference
- D. Both by value

**Q3.** *(True or false)* A lambda with an empty capture list `[]` cannot mutate local variables from the enclosing scope.

- True
- False

**Q4.** *(Predict the output)* What does this snippet print?

```cpp
std::vector<double> v{1.9, 2.9};
std::cout << std::accumulate(v.begin(), v.end(), 0);
```

**Q5.** *(Short answer)* Why is capturing local variables by `[&]` dangerous if the lambda is returned from the function or sent to a background thread?

**Q6.** *(Multiple choice (one answer))* Which `<iterator>` adapter lets `std::copy_if` append into an initially empty `std::vector`?

- A. std::back_inserter
- B. std::make_unique
- C. std::prev
- D. std::distance

---

## Answer key

Try every question before reading this part.

**Q1.** B (Sort the vector first)  
`std::unique` only collapses *adjacent* equal elements, so the vector must be sorted first (and `erase` called afterwards).

**Q2.** A (x by reference, y by value)  
`&x` captures `x` by reference, while `y` without `&` captures a copy of `y`.

**Q3.** True  
Empty capture `[]` captures nothing from the enclosing scope.

**Q4.** 2  
`std::accumulate` with initial value `0` uses `int` addition, truncating `1.9` to `1` and `2.9` to `2`.

**Q5.** When the enclosing function returns, its local variables are destroyed, so the stored references inside the lambda dangle.  
Capture by value (or move ownership with init-captures) whenever a lambda outlives the current stack frame.

**Q6.** A (std::back_inserter)  
`std::back_inserter(dest)` creates an output iterator that calls `dest.push_back(...)` for each written element.
