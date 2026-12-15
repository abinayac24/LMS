## Learning objectives

- test your understanding of `virtual`, `override`, `sealed`, `abstract`, `base`, and `Equals`/`GetHashCode`.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* What happens in C# if a derived class defines a method with the same name as a `virtual` base method WITHOUT writing `override`?

- A. It overrides automatically like Java
- B. It hides the base method instead of overriding polymorphically
- C. It causes a runtime crash
- D. It converts the class to abstract

**Q2.** *(True or false)* Overriding `Equals(object?)` in a C# class without overriding `GetHashCode()` breaks `Dictionary` and `HashSet` lookups.

- True
- False

**Q3.** *(Fill in the blank)* Which keyword prevents any other class from inheriting from a class or overriding a method further?

**Q4.** *(Multiple choice (one answer))* How does a derived class constructor pass arguments to its parent class constructor?

- A. super(args) inside the body
- B. : parent(args)
- C. : base(args)
- D. base.ctor(args)

**Q5.** *(Find the bug)* Why is calling a `virtual` method inside a base class constructor dangerous?

**Q6.** *(True or false)* An `abstract` class can contain constructors, fields, and concrete implemented methods alongside `abstract` methods.

- True
- False

**Q7.** *(Short answer)* Why do C# `record` types often eliminate the need to manually override `Equals` and `GetHashCode`?

---

## Answer key

Try every question before reading this part.

**Q1.** B (It hides the base method instead of overriding polymorphically)  
C# treats the derived method as hiding (`new`) rather than overriding, so calls through a base reference still run the base method.

**Q2.** True  
Equal objects MUST return identical hash codes; use `HashCode.Combine(...)` in `GetHashCode()`.

**Q3.** sealed  
`sealed` locks a class against inheritance or locks an overridden method against further overrides.

**Q4.** C (: base(args))  
Use `: base(args)` after the derived constructor signature.

**Q5.** When the base constructor runs, the derived class constructor has not executed yet, so overridden methods may read uninitialized derived fields.  
Avoid calling virtual methods from constructors.

**Q6.** True  
Unlike pure contracts, `abstract` classes commonly hold shared state and template-method workflows.

**Q7.** Records automatically synthesize value-based `Equals`, `GetHashCode`, `==`, `!=`, and `ToString` from their properties.  
Use `record` for immutable data values and reserve manual `Equals`/`GetHashCode` for custom class cases.
