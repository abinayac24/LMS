## Learning objectives

- test your understanding of generic classes/methods, `where` constraints, `EqualityComparer<T>.Default`, and covariance/contravariance.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* Which constraint must you add to `T` in `static T Min<T>(T a, T b)` so `a.CompareTo(b)` compiles?

- A. where T : class
- B. where T : IComparable<T>
- C. where T : new()
- D. where T : notnull

**Q2.** *(True or false)* `List<Dog>` can be assigned directly to `List<Animal>` in C# because `Dog` inherits from `Animal`.

- True
- False

**Q3.** *(Fill in the blank)* To compare two arbitrary generic values `a` and `b` for equality without boxing value types, use `______<T>.Default.Equals(a, b)`.

**Q4.** *(Multiple choice (one answer))* What does the `out` keyword mean in `public interface IEnumerable<out T>`?

- A. T is covariant (used only in output/return positions)
- B. T is passed by reference
- C. T must be a struct
- D. T is contravariant

**Q5.** *(Find the bug)* Why does `public class Repo<T> { private Dictionary<T, string> _d = []; }` emit a nullability warning without a constraint?

**Q6.** *(True or false)* Generic value-type collections like `List<int>` avoid boxing `int`s onto the heap.

- True
- False

**Q7.** *(Short answer)* When is `where T : new()` needed on a generic factory class?

---

## Answer key

Try every question before reading this part.

**Q1.** B (where T : IComparable<T>)  
`where T : IComparable<T>` guarantees `T` implements `CompareTo(T)`.

**Q2.** False  
`List<T>` is invariant (readable AND writable); assign `List<Dog>` to `IEnumerable<Animal>` or `IReadOnlyList<Animal>` instead.

**Q3.** EqualityComparer  
`EqualityComparer<T>.Default` handles both reference and value types safely.

**Q4.** A (T is covariant (used only in output/return positions))  
`out` marks `T` as covariant (output-only), allowing `IEnumerable<Derived>` to be used where `IEnumerable<Base>` is expected.

**Q5.** `Dictionary<TKey, TValue>` requires `TKey : notnull`; add `where T : notnull` on `Repo<T>`.  
`notnull` ensures keys cannot be nullable types.

**Q6.** True  
Unlike `ArrayList`, `List<int>` stores `int`s directly in a contiguous `int[]` array.

**Q7.** Whenever the generic code needs to instantiate `new T()` using a public parameterless constructor.  
Without `where T : new()`, `new T()` fails to compile.
