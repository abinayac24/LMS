## Learning objectives

- check your understanding of `try/catch/finally`, custom `Error` classes, error `cause`, and debugging tools.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* When does a `finally` block execute?

- A. Only when no error is thrown
- B. Only when catch runs
- C. Always, whether try succeeds or throws
- D. Only in async functions

**Q2.** *(True or false)* Throwing a plain string (`throw 'failed'`) preserves a JavaScript stack trace just like `throw new Error('failed')`.

- True
- False

**Q3.** *(Multiple choice (one answer))* Which ES2022 option attaches an underlying root error when rethrowing a higher-level `Error`?

- A. { parent: err }
- B. { cause: err }
- C. { inner: err }
- D. { source: err }

**Q4.** *(Fill in the blank)* Which global static-analysis tool catches unused variables and suspicious JavaScript patterns before execution?

**Q5.** *(Find the bug)* Why is an empty `catch (e) {}` block considered a serious anti-pattern?

**Q6.** *(Predict the output)* What does this print?

```js
try {
  try { throw new Error("fail"); }
  finally { console.log("finally done"); }
} catch (e) { console.log("caught:", e.message); }
```

**Q7.** *(Short answer)* Why should functions validate external inputs at boundaries rather than letting `NaN` propagate silently?

**Q8.** *(Multiple choice (one answer))* Which built-in error type is thrown automatically when `JSON.parse('{bad')` fails?

- A. TypeError
- B. RangeError
- C. SyntaxError
- D. ReferenceError

---

## Answer key

Try every question before reading this part.

**Q1.** C (Always, whether try succeeds or throws)  
`finally` always runs after `try` (and `catch` if an error occurred), even when `return` or `throw` happens inside `try`.

**Q2.** False  
Only `Error` objects capture `.stack`, `.name`, and `.message` reliably.

**Q3.** B ({ cause: err })  
`new Error('...', { cause: err })` preserves the original error on `.cause`.

**Q4.** ESLint  
ESLint statically analyzes JavaScript source files against configurable rules.

**Q5.** Swallowing errors silently hides bugs and corrupt state, making failures appear much later with no diagnostics.  
Always log, recover explicitly, or rethrow.

**Q6.** `finally done` then `caught: fail`  
`finally` executes before the thrown error propagates to the outer `catch`.

**Q7.** Because `NaN` spreads silently through arithmetic (`NaN + 5 === NaN`), hiding the original invalid input far from where the problem displays.  
Failing loudly at the boundary points straight to the bad input.

**Q8.** C (SyntaxError)  
`JSON.parse` throws a `SyntaxError` on invalid JSON text.
