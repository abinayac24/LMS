## Learning objectives

- test your understanding of overloading, named/optional parameters, tuples, `ref`/`out`/`params`, and recursion.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* Which parameter modifier does NOT require the caller to initialize the variable before calling, and forces the method to assign it before returning?

- A. ref
- B. out
- C. in
- D. params

**Q2.** *(True or false)* Two C# methods can differ ONLY in their return type (e.g., `int Calc(int x)` and `double Calc(int x)`).

- True
- False

**Q3.** *(Fill in the blank)* Which keyword lets a method accept zero or more comma-separated arguments as an array (`Sum(1, 2, 3)`)?

**Q4.** *(Multiple choice (one answer))* What happens in .NET when unbounded recursion exhausts the call stack?

- A. It returns default(T)
- B. It switches to iteration automatically
- C. StackOverflowException terminates the process
- D. It throws OutOfMemoryException

**Q5.** *(Find the bug)* Why does `void Log(string prefix = "INFO", string msg)` fail to compile?

**Q6.** *(Predict the output)* What does `var (a, b) = (10, 20); (a, b) = (b, a); Console.WriteLine($"{a},{b}");` print?

**Q7.** *(Short answer)* When is `in` useful as a parameter modifier in C#?

---

## Answer key

Try every question before reading this part.

**Q1.** B (out)  
`out` passes an uninitialized variable into the method, which must assign it on every return path.

**Q2.** False  
Method overloads must differ in parameter count, parameter types, or parameter modifiers (`ref`/`out`), never return type alone.

**Q3.** params  
`params T[] args` must be the final parameter in the method signature.

**Q4.** C (StackOverflowException terminates the process)  
`.NET` throws `StackOverflowException`, which terminates the process immediately and cannot be caught.

**Q5.** Optional parameters must appear *after* all required parameters (`void Log(string msg, string prefix = "INFO")`).  
Required parameters always precede optional ones.

**Q6.** 20,10  
Tuple deconstruction swaps both values cleanly in one expression.

**Q7.** When passing large custom `struct`s by reference so the runtime avoids copying the struct while preventing the method from modifying it.  
Do not use `in` on small built-in primitives like `int` where copying is already 4 bytes.
