## Learning objectives

- Check your understanding of RAII, `unique_ptr`, `shared_ptr`, `weak_ptr`, `std::move`, and Rule of Zero/Five.

## Questions

**Q1.** *(Multiple choice (one answer))* Which smart pointer should be your default choice for owning a single heap-allocated object?

- A. std::unique_ptr
- B. std::shared_ptr
- C. std::weak_ptr
- D. Raw T*

**Q2.** *(Multiple choice (one answer))* How do you safely access the object observed by a `std::weak_ptr<T> w`?

- A. *w
- B. w.get()
- C. w.lock()
- D. std::move(w)

**Q3.** *(True or false)* Writing `return std::move(local_vec);` when returning a local variable by value is recommended for performance.

- True
- False

**Q4.** *(Fill in the blank)* What design rule says most classes should compose `std::string`, `std::vector`, and smart pointers so they need no custom destructor or copy/move operators?

**Q5.** *(Short answer)* Why should move constructors and move assignment operators be marked `noexcept`?

**Q6.** *(Multiple choice (one answer))* What does `std::exchange(other.ptr_, nullptr)` do inside a move constructor?

- A. Copies the target object
- B. Deletes other.ptr_ immediately
- C. Returns old value of other.ptr_ and replaces it with nullptr
- D. Swaps two vectors

---

## Answer key

Try every question before reading this part.

**Q1.** A (std::unique_ptr)  
`std::unique_ptr` has zero memory/atomic overhead over a raw pointer and enforces clear single ownership.

**Q2.** C (w.lock())  
`w.lock()` atomically returns a `std::shared_ptr<T>` if the object is still alive, or an empty `shared_ptr` otherwise.

**Q3.** False  
`std::move` on a local return value inhibits Named Return Value Optimization (NRVO); just write `return local_vec;`.

**Q4.** Rule of Zero  
Following the Rule of Zero delegates all resource management to tested standard types.

**Q5.** Containers like `std::vector` will only move elements during reallocation if the move constructor is `noexcept` (otherwise they copy to preserve the strong exception guarantee).  
`noexcept` unlocks fast vector growth without copies.

**Q6.** C (Returns old value of other.ptr_ and replaces it with nullptr)  
`std::exchange` returns the old value of `other.ptr_` while setting `other.ptr_` to `nullptr` in one step.
