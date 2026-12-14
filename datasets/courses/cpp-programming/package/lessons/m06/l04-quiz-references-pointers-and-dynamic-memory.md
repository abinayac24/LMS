## Learning objectives

- Assess your understanding of references, pointers, `nullptr`, constness, and dynamic allocation.

## Questions

**Q1.** *(Multiple choice (one answer))* Which property distinguishes a C++ reference from a raw pointer?

- A. A reference can be null
- B. A reference uses -> to access members
- C. A reference must be initialized and cannot be reseated
- D. A reference always lives on the heap

**Q2.** *(Multiple choice (one answer))* How must memory allocated with `int* a = new int[10];` be freed?

- A. delete a;
- B. delete[] a;
- C. free(a);
- D. a = nullptr;

**Q3.** *(True or false)* Calling `delete p;` when `p` is `nullptr` causes undefined behaviour.

- True
- False

**Q4.** *(Predict the output)* What does this code print?

```cpp
int x = 10;
int* p = &x;
int& r = x;
*p = 20;
std::cout << r;
```

**Q5.** *(Short answer)* Why is returning a pointer to a local variable from a function a serious bug?

**Q6.** *(Multiple choice (one answer))* What does `const int* p` declare?

- A. A mutable pointer to a constant int
- B. A constant pointer to a mutable int
- C. A constant pointer to a constant int
- D. A reference to a constant int

**Q7.** *(Find the bug)* What is wrong with `int* a, b;` when the author expects two `int` pointers?

---

## Answer key

Try every question before reading this part.

**Q1.** C (A reference must be initialized and cannot be reseated)  
A reference must bind to a valid object at initialization and cannot be reseated to another object or set to null.

**Q2.** B (delete[] a;)  
Array allocations with `new[]` must always be matched with `delete[]`.

**Q3.** False  
The C++ standard guarantees that `delete nullptr;` and `delete[] nullptr;` are harmless no-ops.

**Q4.** 1  
`p` points to `x`, and `*p = 20` overwrites `x`.

**Q5.** The local variable is destroyed when the function returns, so the returned pointer dangles and points to invalid stack memory.  
Using a dangling pointer causes undefined behaviour and corrupts data or crashes.

**Q6.** A (A mutable pointer to a constant int)  
Reading right-to-left: `p` is a mutable pointer to a `const int` — you can reassign `p`, but cannot modify `*p`.

**Q7.** 2  
The `*` binds to the declarator `a`, not the base type `int`, so `b` is a plain `int`.
