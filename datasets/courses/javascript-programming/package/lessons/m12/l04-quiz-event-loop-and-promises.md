## Learning objectives

- check your understanding of the event loop, microtasks vs macrotasks, Promise states, and combinators.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Predict the output)* In what order are `A`, `B`, `C` printed?

```js
console.log('A');
setTimeout(() => console.log('B'), 0);
Promise.resolve().then(() => console.log('C'));
```

**Q2.** *(Multiple choice (one answer))* Which combinator waits for all Promises to finish and NEVER rejects even if some fail?

- A. Promise.all
- B. Promise.race
- C. Promise.allSettled
- D. Promise.any

**Q3.** *(True or false)* Once a Promise has resolved to a value, calling `reject()` inside the same executor changes it to rejected.

- True
- False

**Q4.** *(Fill in the blank)* What queue holds Promise `.then()` callbacks so they run before the next `setTimeout`?

**Q5.** *(Find the bug)* Why does `Promise.resolve(2).then(x => { x + 1; }).then(console.log)` print `undefined`?

**Q6.** *(Multiple choice (one answer))* Which combinator resolves as soon as the *first* Promise fulfills (ignoring earlier rejections unless all reject)?

- A. Promise.all
- B. Promise.race
- C. Promise.allSettled
- D. Promise.any

**Q7.** *(Short answer)* Why is blocking the JavaScript call stack with a heavy synchronous loop harmful in both browsers and Node servers?

**Q8.** *(True or false)* In `Promise.all([p1, p2, p3])`, if `p2` rejects, `Promise.all` rejects immediately without waiting for `p1` and `p3` to settle.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** `A C B`  
Synchronous `A` runs first, then microtask `C` runs before `setTimeout` macrotask `B`.

**Q2.** C (Promise.allSettled)  
`Promise.allSettled` waits for every Promise and returns `{ status: 'fulfilled'|'rejected', ... }` objects.

**Q3.** False  
Promises settle at most once; subsequent `resolve` or `reject` calls are ignored.

**Q4.** microtask queue  
The microtask queue is drained completely after the call stack empties and before the next macrotask.

**Q5.** The block `{ x + 1; }` has no `return` statement, so the first `.then` resolves to `undefined`.  
Use `x => x + 1` or `{ return x + 1; }`.

**Q6.** D (Promise.any)  
`Promise.any` fulfills with the first successful Promise and only rejects with `AggregateError` if every Promise rejects.

**Q7.** Because JavaScript runs on one thread; while the call stack is busy, no UI events, timers, microtasks, or other requests can be processed.  
Keep CPU-heavy work chunked or offloaded so the event loop stays responsive.

**Q8.** True  
`Promise.all` fails fast on the first rejection; use `Promise.allSettled` when you need every outcome.
