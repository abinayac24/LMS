## Learning objectives

- test your understanding of `try/catch/finally`, `when` filters, `throw;`, `.NET 8` throw helpers, and nullable reference types.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* What is the difference between `throw;` and `throw ex;` inside a `catch (Exception ex)` block?

- A. They are identical
- B. throw; preserves the original stack trace, whereas throw ex; overwrites it
- C. throw ex; runs finally twice
- D. throw; only works for ArgumentException

**Q2.** *(True or false)* When `<Nullable>enable</Nullable>` is active, `string` and `string?` have identical null-checking rules in the compiler.

- True
- False

**Q3.** *(Fill in the blank)* Which .NET 8 static guard checks both `null` and whitespace-only strings in one call (`ArgumentException.______(s)`)?

**Q4.** *(Multiple choice (one answer))* When does a `catch (SqlException ex) when (ex.Number == 4060)` filter run?

- A. Before unwinding the stack into the catch body
- B. After finally executes
- C. Only in Release builds
- D. Only if InnerException is null

**Q5.** *(Find the bug)* Why is using `int.Parse(userText)` inside a `try/catch` loop worse than `int.TryParse(userText, out int n)`?

**Q6.** *(True or false)* A `finally` block executes even if the `try` or `catch` block executes a `return` statement.

- True
- False

**Q7.** *(Short answer)* Why should you pass `inner` to `new MyDomainException("msg", inner)` when rethrowing a lower-level failure?

---

## Answer key

Try every question before reading this part.

**Q1.** B (throw; preserves the original stack trace, whereas throw ex; overwrites it)  
`throw;` preserves the original stack trace; `throw ex;` resets the stack trace to the `catch` block.

**Q2.** False  
`string` warns on potential `null` assignment/dereference; `string?` warns if you dereference without a null check.

**Q3.** ThrowIfNullOrWhiteSpace  
`ArgumentException.ThrowIfNullOrWhiteSpace(s)` throws `ArgumentNullException` on `null` and `ArgumentException` on empty/whitespace.

**Q4.** A (Before unwinding the stack into the catch body)  
The `when` filter evaluates before stack unwinding; if false, the stack stays intact while searching outer handlers.

**Q5.** Exceptions carry heavy stack-capture overhead and clutter control flow; use `TryParse` for routine expected validation.  
Reserve exceptions for truly exceptional failures.

**Q6.** True  
`finally` always runs before control leaves the `try/catch/finally` construct.

**Q7.** Attaching `inner` preserves the root-cause exception type, message, and stack trace on `.InnerException` for diagnostics.  
Never discard lower-level failure context.
