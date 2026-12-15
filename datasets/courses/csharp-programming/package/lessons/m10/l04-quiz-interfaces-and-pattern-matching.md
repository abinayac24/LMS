## Learning objectives

- test your understanding of C# interfaces, composition, `is`/`as`, property patterns, and list patterns.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* How many interfaces can a single C# class implement?

- A. At most one
- B. At most two
- C. Any number of interfaces
- D. Only zero if it has a base class

**Q2.** *(True or false)* Writing `if (obj is not null)` can be bypassed if `obj`'s class overloads `operator !=`.

- True
- False

**Q3.** *(Fill in the blank)* In C# 11 list patterns, which token matches zero or more elements (`[1, ______, 9]`)?

**Q4.** *(Multiple choice (one answer))* What is the safest replacement for `(Customer)obj` when `obj` might not be a `Customer`?

- A. (Customer)obj inside a loop
- B. if (obj is Customer c)
- C. obj.ToString()
- D. typeof(Customer)

**Q5.** *(Find the bug)* Why does `public class MySvc : IPay, INotify` fail to compile if `MySvc` omits one method from `INotify`?

**Q6.** *(Predict the output)* What does `new int[] { 5, 6, 7 } is [5, .. var rest]` bind `rest` to?

**Q7.** *(Short answer)* Explain why accepting interfaces like `IPaymentGateway` in a constructor improves testability.

---

## Answer key

Try every question before reading this part.

**Q1.** C (Any number of interfaces)  
A class can inherit from at most one base class, yet implement any number of interfaces.

**Q2.** False  
Pattern matching (`is null` / `is not null`) bypasses overloaded `==` / `!=` operators and always checks true nullability.

**Q3.** ..  
The slice pattern `..` matches any span of zero or more elements.

**Q4.** B (if (obj is Customer c))  
`if (obj is Customer c)` checks the type and binds `c` only when the check succeeds, avoiding `InvalidCastException`.

**Q5.** Every non-abstract class must implement all non-default members of every interface it lists.  
Implement every interface method with `public` visibility.

**Q6.** [6, 7]  
`.. var rest` slices the remaining elements `[6, 7]`.

**Q7.** Tests can pass a fast deterministic in-memory fake implementing `IPaymentGateway` without hitting real payment APIs or networks.  
Dependency injection decouples domain logic from external I/O.
