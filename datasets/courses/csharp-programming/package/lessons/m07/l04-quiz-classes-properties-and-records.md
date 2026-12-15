## Learning objectives

- test your understanding of C# properties (`init`, `required`, `private set`), encapsulation, and `record` value equality.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* What does the `init;` accessor on a property permit?

- A. Mutation anywhere inside the assembly
- B. Assignment only during construction / object initialization
- C. Lazy computation on every read
- D. Automatic serialization skipping

**Q2.** *(True or false)* Comparing two instances of a C# `record` with identical property values using `==` evaluates to `true`.

- True
- False

**Q3.** *(Fill in the blank)* Which C# keyword creates a non-destructive copy of a `record` with one or more properties changed (`user ______ { Role = "Admin" }`)?

**Q4.** *(Multiple choice (one answer))* Why should a class return `IReadOnlyList<T>` instead of `List<T>` from a public collection property?

- A. IReadOnlyList is faster to sort
- B. List<T> cannot be used in foreach
- C. IReadOnlyList prevents callers from mutating internal collection state directly
- D. List<T> is deprecated in .NET 8

**Q5.** *(Find the bug)* What happens when a property writes `public int Age { get => Age; set => Age = value; }`?

**Q6.** *(Multiple choice (one answer))* Which C# 11 modifier forces callers using an object initializer to assign a property at compile time?

- A. required
- B. readonly
- C. const
- D. sealed

**Q7.** *(Short answer)* When is `readonly record struct` preferable to a `record` class?

---

## Answer key

Try every question before reading this part.

**Q1.** B (Assignment only during construction / object initialization)  
An `init` property can be assigned in the constructor or object initializer (`new User { Email = ... }`) and becomes read-only afterwards.

**Q2.** True  
`record` types override `Equals`, `GetHashCode`, `==`, and `!=` to compare values rather than object references.

**Q3.** with  
The `with` expression clones the record and applies the specified `init` updates.

**Q4.** C (IReadOnlyList prevents callers from mutating internal collection state directly)  
Exposing `List<T>` lets external callers call `.Add()` or `.Clear()`, bypassing class validation; `IReadOnlyList<T>` allows indexing/counting without mutation.

**Q5.** Accessing `Age` inside its own `get`/`set` causes infinite recursion and crashes with `StackOverflowException`. Use `{ get; set; }` or a private `_age` field.  
Never reference the property's own name inside its own getter or setter.

**Q6.** A (required)  
`required` tells the compiler to reject `new Item()` if `Name` was not initialized.

**Q7.** For small, short-lived, immutable value types (like `Money`, `Point`, `DateRange`) where stack/inline allocation avoids heap GC pressure.  
Avoid large mutable structs because structs are copied by value on assignment.
