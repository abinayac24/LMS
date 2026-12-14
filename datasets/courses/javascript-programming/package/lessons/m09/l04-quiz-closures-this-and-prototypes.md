## Learning objectives

- check your understanding of lexical closures, `this` binding rules, `bind`, and prototypes.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Predict the output)* What does this print?

```js
function make(){ let n=0; return ()=>++n; }
const a=make(), b=make();
console.log(a(), a(), b());
```

**Q2.** *(Multiple choice (one answer))* How does an arrow function determine its `this` value?

- A. From the object before the dot at call time
- B. It is always null
- C. From the enclosing lexical scope where it was defined
- D. From arguments[0]

**Q3.** *(True or false)* Calling `fn.bind(obj)` invokes `fn` immediately with `this` set to `obj`.

- True
- False

**Q4.** *(Find the bug)* Why does `setTimeout(user.greet, 100)` lose `user` as `this`?

**Q5.** *(Fill in the blank)* Which method returns the prototype of an object `x`?

**Q6.** *(Multiple choice (one answer))* In a `for (var i = 0; i < 3; i++)` loop pushing callbacks `() => i`, what do all callbacks return later?

- A. 0, 1, 2
- B. 3, 3, 3
- C. undefined, undefined, undefined
- D. Throws ReferenceError

**Q7.** *(Short answer)* Name one practical risk of holding large objects inside long-lived closures.

**Q8.** *(Multiple choice (one answer))* What does `fn.call(obj, 1, 2)` do?

- A. Invokes fn immediately with this=obj and args 1, 2
- B. Returns a new bound function without calling it
- C. Attaches fn to obj.prototype
- D. Creates a new class instance

---

## Answer key

Try every question before reading this part.

**Q1.** `1 2 1`  
Each call to `make()` creates a separate `n` binding.

**Q2.** C (From the enclosing lexical scope where it was defined)  
Arrow functions do not bind their own `this`; they inherit `this` from their enclosing lexical scope.

**Q3.** False  
`bind` returns a new bound function without calling it yet; `call` and `apply` invoke immediately.

**Q4.** Passing `user.greet` passes only the function reference, detached from `user`. Wrap it `() => user.greet()` or use `user.greet.bind(user)`.  
Method syntax only sets `this` when called directly as `obj.method()`.

**Q5.** `Object.getPrototypeOf`  
`Object.getPrototypeOf(x)` inspects the `[[Prototype]]` link safely.

**Q6.** B (3, 3, 3)  
`var` has function scope (one shared `i`), so every closure reads `3` after the loop ends.

**Q7.** Variables referenced by an active closure cannot be garbage-collected until the closure itself becomes unreachable, potentially retaining unexpected memory.  
Avoid capturing large buffers when you only need a small field from them.

**Q8.** A (Invokes fn immediately with this=obj and args 1, 2)  
`call` invokes `fn` immediately with `this` set to `obj` and passes `1` and `2` as positional arguments.
