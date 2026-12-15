## Learning objectives

- test your understanding of `Action`, `Func`, `Predicate`, lambda closures, and `event EventHandler<T>`.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* What is the signature of `Func<string, int, bool>`?

- A. Takes bool, returns string and int
- B. Takes no args, returns bool
- C. Takes (string, int) and returns bool
- D. Takes (string) and returns int

**Q2.** *(True or false)* Marking a delegate field with the `event` keyword prevents external classes from replacing all subscribers with `=` or invoking it directly.

- True
- False

**Q3.** *(Fill in the blank)* Which thread-safe operator should you use when raising an event (`MyEvent______(this, args)`) in case there are zero subscribers?

**Q4.** *(Find the bug)* Why does `for (int i = 0; i < 3; i++) list.Add(() => i);` produce lambdas that all return `3`?

**Q5.** *(Multiple choice (one answer))* Which built-in delegate represents a void-returning method taking two `int` parameters?

- A. Action<int, int>
- B. Func<int, int>
- C. Predicate<int, int>
- D. EventHandler<int>

**Q6.** *(True or false)* If a short-lived object subscribes (`+=`) to an event on a long-lived singleton and never unsubscribes (`-=`), the short-lived object can leak memory.

- True
- False

**Q7.** *(Short answer)* When does `Func<T, bool>` vs `Predicate<T>` matter in .NET?

---

## Answer key

Try every question before reading this part.

**Q1.** C (Takes (string, int) and returns bool)  
In `Func<...>`, all leading type arguments are parameters and the final type argument is the return type.

**Q2.** True  
External callers can only use `+=` and `-=` on an `event`.

**Q3.** ?.Invoke  
`MyEvent?.Invoke(this, args)` avoids null-reference crashes and multi-threaded check-then-call races.

**Q4.** C# `for` loop variables are shared across all iterations, so every lambda captures the same `i` reference; copy `int k = i;` inside the loop.  
`foreach` creates a fresh loop variable per iteration, whereas `for` does not.

**Q5.** A (Action<int, int>)  
`Action<int, int>` returns `void` and accepts two `int` parameters.

**Q6.** True  
The singleton's event invocation list keeps a strong reference to the subscriber instance.

**Q7.** `List<T>.Find` / `RemoveAll` take `Predicate<T>`, whereas LINQ (`Where`, `Any`, `FirstOrDefault`) takes `Func<T, bool>`; prefer `Func<T, bool>` in new APIs for LINQ compatibility.  
Both represent `(T) -> bool`, though they are distinct delegate types.
