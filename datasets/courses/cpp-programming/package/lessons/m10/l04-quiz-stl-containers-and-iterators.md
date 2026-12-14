## Learning objectives

- Check your knowledge of STL container time complexities, lookups, and iterator invalidation.

## Questions

**Q1.** *(Multiple choice (one answer))* Which container gives $O(1)$ average lookup by key without maintaining sorted key order?

- A. std::vector
- B. std::map
- C. std::unordered_map
- D. std::list

**Q2.** *(Multiple choice (one answer))* What happens when you evaluate `m["missing"]` on a non-const `std::map<std::string, int>`?

- A. It throws std::out_of_range
- B. It inserts "missing" -> 0 into the map
- C. It returns -1
- D. It fails to compile

**Q3.** *(True or false)* Inserting a new key into a `std::map` invalidates iterators to existing elements.

- True
- False

**Q4.** *(Fill in the blank)* Which C++20 function removes elements matching a predicate from `vector`, `map`, or `set` without writing a manual erase loop?

**Q5.** *(Short answer)* Why is `std::vector` usually faster than `std::list` even when inserting/removing in small collections?

**Q6.** *(Multiple choice (one answer))* What does `std::map::lower_bound(k)` return?

- A. The largest element strictly less than k
- B. The first element with key >= k
- C. The exact element equal to k or nullptr
- D. The last element in the map

---

## Answer key

Try every question before reading this part.

**Q1.** C (std::unordered_map)  
`std::unordered_map` uses a hash table for $O(1)$ average lookup; `std::map` uses a balanced binary tree ($O(\log N)$).

**Q2.** B (It inserts "missing" -> 0 into the map)  
`operator[]` inserts a default-initialized entry (`0`) for `"missing"` if the key does not exist.

**Q3.** False  
Node-based associative containers (`std::map`, `std::set`) keep existing iterators and references valid across insertions.

**Q4.** std::erase_if  
`std::erase_if(container, pred)` safely handles container-specific erasure semantics.

**Q5.** Contiguous memory in `std::vector` gives far better CPU cache locality and avoids per-node heap allocations.  
Modern CPUs prefetch contiguous cache lines much faster than chasing linked-list pointers.

**Q6.** B (The first element with key >= k)  
`lower_bound(k)` returns an iterator to the first element whose key is not less than `k` (`key >= k`), or `end()` if none exists.
