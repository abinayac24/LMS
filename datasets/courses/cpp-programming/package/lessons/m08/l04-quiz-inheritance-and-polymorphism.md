## Learning objectives

- Check your understanding of `virtual`, `override`, `final`, pure virtual interfaces, object slicing, and virtual destructors.

## Questions

**Q1.** *(Multiple choice (one answer))* Why should a polymorphic base class declare `virtual ~Base() = default;`?

- A. To allow multiple inheritance
- B. To make the class abstract
- C. To ensure the derived destructor runs when deleted via Base*
- D. To prevent copying

**Q2.** *(Multiple choice (one answer))* What happens when you pass a `Derived` object by value to `void f(Base b)`?

- A. Object slicing discards the Derived part
- B. Dynamic dispatch still calls Derived methods
- C. Compilation always fails
- D. Derived is moved onto the heap

**Q3.** *(True or false)* A class with at least one pure virtual function (`= 0`) can still have constructors and non-virtual helper methods.

- True
- False

**Q4.** *(Fill in the blank)* Which C++11 specifier tells the compiler to verify that a derived method actually matches a base virtual signature?

**Q5.** *(Short answer)* When is composition (`has-a`) preferred over public inheritance (`is-a`)?

**Q6.** *(Multiple choice (one answer))* Which keyword prevents any further class from inheriting from a class or overriding a virtual method?

- A. const
- B. static
- C. final
- D. explicit

---

## Answer key

Try every question before reading this part.

**Q1.** C (To ensure the derived destructor runs when deleted via Base*)  
Deleting a derived object through a `Base*` without a virtual destructor triggers undefined behaviour and skips the derived destructor.

**Q2.** A (Object slicing discards the Derived part)  
Passing by value copies only the `Base` subobject and discards `Derived` fields and behaviour (object slicing).

**Q3.** True  
Abstract base classes often initialize shared base state in constructors and provide non-virtual helpers, even though they cannot be instantiated directly.

**Q4.** override  
`override` makes signature mismatches (like missing `const`) a compile-time error.

**Q5.** Whenever one class simply uses another class's capabilities internally rather than needing substitutable polymorphic behaviour.  
Composition avoids tight coupling and keeps public interfaces smaller.

**Q6.** C (final)  
`final` on a class forbids subclassing, and `final` on a virtual method forbids further overrides in subclasses (and lets the compiler devirtualize direct calls).
