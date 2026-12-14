## Learning objectives

- test your mastery across JavaScript types, closures, classes, async/await, Fetch, Browser DOM, Node.js, REST APIs, and `node:test`.

Attempt every question before reading the answer key at the end.

## Questions

**Q1.** *(Predict the output)* What does this print?

```js
console.log(0 ?? 'fallback', 0 || 'fallback');
```

**Q2.** *(Multiple choice (one answer))* What happens when `fetch('/unknown')` receives an HTTP 404 status from the server?

- A. It automatically rejects with Error('404')
- B. It resolves with response.ok === false
- C. It retries 3 times
- D. It returns null

**Q3.** *(Multiple choice (one answer))* Which queue runs first right after synchronous code finishes on the call stack?

- A. Microtask queue (Promises)
- B. Macrotask queue (setTimeout)
- C. File I/O thread pool
- D. DOM layout queue

**Q4.** *(True or false)* A subclass constructor can access `#private` fields declared on its parent class.

- True
- False

**Q5.** *(Fill in the blank)* To safely render user-provided text inside a browser DOM element without XSS risk, assign to `el.______`.

**Q6.** *(Find the bug)* Why does `[1, 2].forEach(async x => await save(x))` fail to wait for all saves?

**Q7.** *(Multiple choice (one answer))* Which built-in class parses `req.url` paths and query strings cleanly in `node:http` servers?

- A. JSON
- B. RegExp
- C. URL
- D. Buffer

**Q8.** *(True or false)* Calling `assert.equal([1, 2], [1, 2])` in `node:assert/strict` passes.

- True
- False

**Q9.** *(Short answer)* Why should automated HTTP integration tests listen on port `0` (`server.listen(0, '127.0.0.1')`)?

**Q10.** *(Short answer)* Explain why `structuredClone(obj)` or explicit nested spread is needed instead of `{ ...obj }` for nested config objects.

---

## Answer key

Try every question before reading this part.

**Q1.** `0 'fallback'`  
`??` preserves `0`, whereas `||` falls back on any falsy value including `0`.

**Q2.** B (It resolves with response.ok === false)  
`fetch` resolves normally with `response.ok === false` and `response.status === 404`.

**Q3.** A (Microtask queue (Promises))  
The microtask queue (Promise `.then`/`await` continuations) drains completely before the next macrotask (`setTimeout`).

**Q4.** False  
`#private` fields are strictly scoped to the class body that declares them.

**Q5.** `textContent`  
`textContent` treats text literally without HTML parsing.

**Q6.** `forEach` ignores returned Promises; use `await Promise.all(items.map(save))` or `for (const x of items) await save(x);`.  
Never use `async` callbacks inside `Array.prototype.forEach`.

**Q7.** C (URL)  
`new URL(req.url, 'http://localhost')` exposes `.pathname` and `.searchParams`.

**Q8.** False  
`assert.equal` checks reference equality (`Object.is`); use `assert.deepEqual` for arrays/objects.

**Q9.** Port `0` lets the OS pick a free ephemeral port automatically, preventing port conflicts across parallel test runs.  
Read the assigned port from `server.address().port`.

**Q10.** `{ ...obj }` only performs a shallow one-level copy, so nested objects remain shared by reference and mutations leak back to the original.  
`structuredClone` performs a true deep clone.
