## Learning objectives

- check your understanding of `async`/`await`, parallel `Promise.all`, `fetch`, `response.ok`, and `AbortController`.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* What does an `async` function ALWAYS return?

- A. undefined
- B. A Promise
- C. The raw value synchronously
- D. An EventEmitter

**Q2.** *(True or false)* Calling `fetch('/missing')` automatically rejects the Promise when the server responds with HTTP 404.

- True
- False

**Q3.** *(Multiple choice (one answer))* Why should you avoid `items.forEach(async (item) => await work(item))`?

- A. forEach is deprecated in ES2022
- B. It runs sequentially too slowly
- C. forEach does not await returned Promises
- D. It throws SyntaxError

**Q4.** *(Fill in the blank)* To attach a 3-second timeout to a `fetch` request, pass `signal: AbortSignal.______(3000)`.

**Q5.** *(Find the bug)* How can you speed up `const a = await getA(); const b = await getB();` when `getA` and `getB` are independent?

**Q6.** *(Short answer)* Why can `await response.json()` only be called once on a single `Response` object?

**Q7.** *(Predict the output)* What does `async function f() { return 42; } console.log(f() instanceof Promise);` print?

---

## Answer key

Try every question before reading this part.

**Q1.** B (A Promise)  
Every `async` function wraps its return value (or thrown error) in a `Promise`.

**Q2.** False  
`fetch` only rejects on network/abort errors; you must check `if (!response.ok)` for 4xx/5xx HTTP errors.

**Q3.** C (forEach does not await returned Promises)  
`forEach` ignores the Promises returned by the callback and returns immediately without waiting.

**Q4.** `timeout`  
`AbortSignal.timeout(ms)` creates an automatically aborting `AbortSignal`.

**Q5.** Launch both together with `const [a, b] = await Promise.all([getA(), getB()]);` so they run concurrently.  
Sequential awaits wait for `getA` to finish before even starting `getB`.

**Q6.** The response body is a readable stream that is consumed the first time `.json()` or `.text()` reads it.  
Store the parsed result in a variable (or call `response.clone()` beforehand if needed).

**Q7.** `true`  
Calling an `async` function always produces a `Promise` instance.
