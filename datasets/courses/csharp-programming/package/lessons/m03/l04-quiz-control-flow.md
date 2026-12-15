## Learning objectives

- test your understanding of `if`, `switch` statements, `switch` expressions, and C# loop constructs.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* What happens in C# if a non-empty `case` inside a `switch` statement omits `break` (or `return`/`throw`)?

- A. It falls through to the next case
- B. It logs a runtime warning
- C. It fails to compile
- D. It executes default

**Q2.** *(True or false)* Writing `if (x)` where `x` is an `int` compiles in C# just like in C++.

- True
- False

**Q3.** *(Fill in the blank)* In a C# `switch` expression, which symbol represents the catch-all default arm?

**Q4.** *(Multiple choice (one answer))* Which loop guarantees its body executes at least once even if the condition is initially false?

- A. while
- B. do-while
- C. for
- D. foreach

**Q5.** *(Find the bug)* Why does modifying a `List<int>` with `list.Remove(x)` inside `foreach (int x in list)` fail at runtime?

**Q6.** *(Predict the output)* What does `Console.WriteLine(5 switch { >= 10 => "A", >= 4 => "B", _ => "C" });` print?

**Q7.** *(Short answer)* Why does the C# compiler reject placing `>= 60 => "D"` before `>= 90 => "A"` in a `switch` expression?

---

## Answer key

Try every question before reading this part.

**Q1.** C (It fails to compile)  
C# forbids implicit fall-through between non-empty cases and rejects the code at compile time.

**Q2.** False  
C# requires a `bool` expression inside `if`, `while`, and `for` conditions; write `if (x != 0)`.

**Q3.** _  
The discard pattern `_` matches any remaining value.

**Q4.** B (do-while)  
`do { ... } while (cond);` evaluates the condition after each iteration.

**Q5.** `foreach` uses an enumerator that detects collection modification and throws `InvalidOperationException`. Use `list.RemoveAll(...)` or iterate backward with `for`.  
Never add or remove elements on a collection while iterating over it with `foreach`.

**Q6.** B  
5 fails `>= 10` and matches `>= 4`, yielding `B`.

**Q7.** Every value `>= 90` already matches `>= 60`, making the `>= 90` arm unreachable — C# flags unreachable pattern arms as compile errors.  
Order `switch` expression arms from most specific to most general.
