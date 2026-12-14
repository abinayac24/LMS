## Learning objectives

- check your understanding of `node:test`, `node:assert/strict`, mocking, and test isolation.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* Why should you import `node:assert/strict` rather than `node:assert`?

- A. node:assert is removed in Node 22
- B. assert/strict uses strict equality (===) rather than loose ==
- C. assert/strict supports async tests while assert does not
- D. assert/strict formats colors

**Q2.** *(True or false)* Using `assert.equal({ a: 1 }, { a: 1 })` passes because both objects have identical properties.

- True
- False

**Q3.** *(Find the bug)* What is wrong with `test('fails', () => { assert.rejects(() => asyncFn()); });`?

**Q4.** *(Fill in the blank)* Which `t.mock` helper creates a spy/mock function inside a `node:test` test?

**Q5.** *(Multiple choice (one answer))* Why should HTTP integration tests call `server.listen(0, '127.0.0.1')` instead of port `3000`?

- A. Port 0 enables HTTPS
- B. Port 3000 is blocked in browsers
- C. Port 0 assigns a free ephemeral port and prevents collisions
- D. Port 0 skips TCP

**Q6.** *(True or false)* Test cleanup registered with `t.after(...)` runs even if an earlier assertion in that test throws.

- True
- False

**Q7.** *(Short answer)* Explain why `beforeEach` improves reliability in stateful test suites.

**Q8.** *(Multiple choice (one answer))* Which `node:assert/strict` method verifies that a synchronous function call throws a specific error?

- A. assert.rejects
- B. assert.throws
- C. assert.fail
- D. assert.doesNotThrow

---

## Answer key

Try every question before reading this part.

**Q1.** B (assert/strict uses strict equality (===) rather than loose ==)  
`node:assert/strict` uses strict equality (`===`) by default instead of loose `==` coercion.

**Q2.** False  
`assert.equal` checks reference identity (`Object.is`); use `assert.deepEqual` for structural comparison.

**Q3.** `assert.rejects` returns a Promise that is neither `await`ed nor returned, so the test exits early and never checks the rejection.  
Make the test `async` and `await assert.rejects(...)`.

**Q4.** `t.mock.fn`  
`t.mock.fn(impl)` tracks calls, arguments, and return values.

**Q5.** C (Port 0 assigns a free ephemeral port and prevents collisions)  
Port `0` asks the OS for an available ephemeral port, preventing `EADDRINUSE` conflicts when tests run in parallel.

**Q6.** True  
`t.after` behaves like `finally` for per-test teardown.

**Q7.** Resetting shared fixtures before every test ensures each test runs independently regardless of execution order or prior failures.  
Test isolation eliminates order-dependent flakiness.

**Q8.** B (assert.throws)  
`assert.throws(() => fn(), ErrorTypeOrRegex)` invokes the callback and fails if it does not throw a matching error.
