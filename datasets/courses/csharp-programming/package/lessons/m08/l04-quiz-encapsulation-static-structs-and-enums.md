## Learning objectives

- test your understanding of access modifiers, `static` classes, extension methods, `struct` vs `class`, `[Flags]` enums, and `IDisposable`.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* What makes a method inside a `static class` an **extension method** for `string`?

- A. Marking the method virtual
- B. Prefixing the first parameter with `this` inside a top-level non-generic static class
- C. Inheriting from System.String
- D. Naming it Extension_...

**Q2.** *(True or false)* In C#, assigning one `struct` variable to another (`var b = a;`) copies the struct's data rather than sharing a single heap reference.

- True
- False

**Q3.** *(Fill in the blank)* Which statement ensures `Dispose()` is called automatically when an `IDisposable` object leaves scope?

**Q4.** *(Multiple choice (one answer))* Which attribute lets an `enum` combine bit-flags like `Read | Write` and format them cleanly in `ToString()`?

- A. [Bitmask]
- B. [Serializable]
- C. [Flags]
- D. [EnumData]

**Q5.** *(Find the bug)* Why does `Enum.TryParse<Color>("999", out var c)` return `true` even though `999` is not a named `Color`?

**Q6.** *(Multiple choice (one answer))* Which access modifier restricts visibility strictly to the current `.cs` source file (introduced in C# 11)?

- A. private
- B. protected
- C. internal
- D. file

**Q7.** *(Short answer)* Why should custom `struct`s almost always be declared `readonly`?

---

## Answer key

Try every question before reading this part.

**Q1.** B (Prefixing the first parameter with `this` inside a top-level non-generic static class)  
Placing `this` before the first parameter (`this string s`) tells the C# compiler to expose it with dot-notation on `string` values.

**Q2.** True  
`struct`s are value types; assignments pass copies.

**Q3.** using  
`using var x = ...;` or `using (var x = ...) { ... }` guarantees deterministic disposal.

**Q4.** C ([Flags])  
`[Flags]` marks a bitfield enum with power-of-two values.

**Q5.** `Enum.TryParse` accepts numeric strings as valid underlying enum values; always pair it with `Enum.IsDefined(c)` when validating external input.  
Checking `Enum.IsDefined` rejects undefined numeric integers.

**Q6.** D (file)  
`file class Helper` limits visibility to that single file.

**Q7.** Because structs are copied by value on assignments, property accesses, and method calls; mutable structs frequently lead to silent edits on discarded temporary copies.  
Use `readonly record struct` for small immutable values and `class` for mutable entities.
