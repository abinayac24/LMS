## Learning objectives

- check your understanding of ES classes, `#private` fields, `get`/`set`, `static`, `extends`, and composition.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* What happens when code outside a class tries to read `obj.#secret`?

- A. It returns undefined
- B. It logs a warning
- C. It throws a SyntaxError
- D. It converts #secret to a string

**Q2.** *(True or false)* A subclass using `extends` can directly read `#private` fields declared in its parent class.

- True
- False

**Q3.** *(Multiple choice (one answer))* In a derived class constructor, when must `super(...)` be called?

- A. Before accessing `this`
- B. After setting `this` properties
- C. Only if the parent has arguments
- D. Never; it is automatic

**Q4.** *(Predict the output)* What does this print?

```js
class Box { #v = 10; get doubled() { return this.#v * 2; } }
console.log(new Box().doubled);
```

**Q5.** *(Fill in the blank)* Which keyword defines a method belonging to the class itself (`ClassName.create()`) rather than instances?

**Q6.** *(Find the bug)* Why does `const u = User('Ana');` throw `TypeError` for `class User {}`?

**Q7.** *(Short answer)* Why is composition often preferred over multi-level `extends` hierarchies?

**Q8.** *(True or false)* Class declarations in JavaScript execute in strict mode automatically even without `'use strict';`.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** C (It throws a SyntaxError)  
`#private` fields are enforced at parse/runtime by JavaScript and cause a SyntaxError outside the declaring class.

**Q2.** False  
`#private` fields are strictly private to the class body where they are declared; expose values via methods or getters if subclasses need them.

**Q3.** A (Before accessing `this`)  
JavaScript requires `super(...)` before any reference to `this` in a subclass constructor.

**Q4.** `20`  
`get doubled()` behaves like a computed property rather than a method call.

**Q5.** `static`  
`static` methods are attached to the constructor function rather than `ClassName.prototype`.

**Q6.** ES2015 classes must be instantiated with `new User('Ana')`; calling a class without `new` is forbidden.  
Use `new` (or provide a `static create(...)` factory).

**Q7.** Composition lets an object combine or swap independent capabilities at runtime without locking into a single rigid parent chain.  
Collaborators only need to satisfy the expected methods (duck typing).

**Q8.** True  
All code inside a `class` body runs in strict mode by language specification.
