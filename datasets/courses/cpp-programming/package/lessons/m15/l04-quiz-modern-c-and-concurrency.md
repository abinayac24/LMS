## Learning objectives

- Check your understanding of `optional`, `variant`, C++20 `ranges`, `jthread`, `scoped_lock`, `atomic`, and `async`.

## Questions

**Q1.** *(Multiple choice (one answer))* What happens if a joinable `std::thread` goes out of scope without `.join()` or `.detach()`?

- A. It joins automatically
- B. It detaches silently
- C. std::terminate() is called and the program aborts
- D. The compiler refuses to compile

**Q2.** *(Multiple choice (one answer))* Which standard type safely models a value that may either exist or be absent without pointers or magic `-1` sentinels?

- A. std::variant<T>
- B. std::optional<T>
- C. std::weak_ptr<T>
- D. std::future<T>

**Q3.** *(True or false)* C++20 `std::views::filter` allocates a brand-new `std::vector` before passing elements to the next pipe stage.

- True
- False

**Q4.** *(Fill in the blank)* Which RAII lock wrapper introduced in C++17 can safely lock one or more mutexes at once without deadlock?

**Q5.** *(Short answer)* Why is `std::atomic<int>` preferred over a plain `int` when two threads increment a shared counter without a mutex?

---

## Answer key

Try every question before reading this part.

**Q1.** C (std::terminate() is called and the program aborts)  
`std::thread::~thread()` calls `std::terminate()` if the thread is still joinable; C++20 `std::jthread` joins automatically instead.

**Q2.** B (std::optional<T>)  
`std::optional<T>` represents an optional value explicitly and avoids heap allocation.

**Q3.** False  
Range views are lazy adapters: elements are filtered and transformed on demand during iteration with no temporary container allocation.

**Q4.** std::scoped_lock  
`std::scoped_lock` acquires all passed mutexes safely using a deadlock-avoidance algorithm and unlocks them on scope exit.

**Q5.** Concurrent unsynchronized writes to a plain `int` are a data race (undefined behaviour), whereas `std::atomic<int>` guarantees race-free atomic updates.  
Atomics provide hardware-level synchronization for simple counters and flags.
