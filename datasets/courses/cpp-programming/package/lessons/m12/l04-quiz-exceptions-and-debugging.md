## Learning objectives

- Verify your understanding of exception catching, stack unwinding, `noexcept`, and assertions.

## Questions

**Q1.** *(Multiple choice (one answer))* How should exceptions normally be caught in C++?

- A. By value: catch (std::exception e)
- B. By const reference: catch (const std::exception& e)
- C. By pointer: catch (std::exception* e)
- D. With goto

**Q2.** *(Multiple choice (one answer))* What happens to `assert(do_work())` when compiled in Release mode (`-DNDEBUG`)?

- A. It throws std::runtime_error
- B. It runs do_work() and logs warnings
- C. The entire call to do_work() disappears
- D. It fails to compile

**Q3.** *(True or false)* When catching derived and base exception classes, the derived `catch` block must appear *before* the base `catch` block.

- True
- False

**Q4.** *(Fill in the blank)* Which keyword marks a function (such as a swap or move constructor) as guaranteed not to throw exceptions?

**Q5.** *(Short answer)* Explain what the strong exception guarantee means for a function like `append_positive`.

**Q6.** *(Multiple choice (one answer))* Which compiler flags enable AddressSanitizer and UndefinedBehaviorSanitizer in GCC and Clang?

- A. -O3 -DNDEBUG
- B. -fsanitize=address,undefined
- C. -std=c++20 -pthread
- D. -Wall -Werror

---

## Answer key

Try every question before reading this part.

**Q1.** B (By const reference: catch (const std::exception& e))  
Catching by `const&` preserves polymorphic error messages without slicing or extra copying.

**Q2.** C (The entire call to do_work() disappears)  
With `NDEBUG` defined, `assert(...)` compiles to nothing, so `do_work()` is skipped completely.

**Q3.** True  
`catch` blocks are tested top-to-bottom; putting `catch (const std::exception&)` first would intercept derived exceptions before their specific handler.

**Q4.** noexcept  
`noexcept` lets callers and STL containers rely on non-throwing operations for strong exception safety.

**Q5.** If the function throws an exception, the program state (the target container) remains completely unchanged, as if the call never happened.  
Often implemented by preparing changes on a temporary copy and swapping with `noexcept` `swap`.

**Q6.** B (-fsanitize=address,undefined)  
`-fsanitize=address,undefined` instruments binaries at compile time to catch out-of-bounds memory accesses, leaks, and undefined behaviour.
