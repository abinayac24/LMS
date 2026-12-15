## Learning objectives

- Check your understanding of exceptions, custom types, logging and error configuration.
- Decide when to catch, when to rethrow and when to let an exception propagate.

## Questions

**Q1.** *(Multiple choice (one answer))* Which interface do both `Exception` and `Error` implement?

- A. Stringable
- B. Throwable
- C. Countable
- D. ErrorInterface

**Q2.** *(True or false)* A `finally` block runs even when the `try` block returns.

- True
- False

**Q3.** *(Predict the output)* What does this print?

```php
try { throw new Exception(); } catch (Exception) { echo 'b'; } finally { echo 'a'; }
```

**Q4.** *(Multiple choice (one answer))* Why must `catch (InvalidArgumentException $e)` come before `catch (LogicException $e)`?

- A. Alphabetical order
- B. PHP requires it
- C. The broader type would catch it first
- D. Performance

**Q5.** *(Multiple choice (several answers))* Which are good practices for production error handling?

- A. display_errors off
- B. log errors with context
- C. show getMessage() to users
- D. keep the previous exception when wrapping

**Q6.** *(Fill in the blank)* To wrap a low-level exception pass it as the ___ argument of the new exception's constructor.

**Q7.** *(Find the bug)* What is wrong with this code?

```php
try {
    $data = loadData();
} catch (Exception $e) {
}
process($data);
```

**Q8.** *(Short answer)* When is a return value better than an exception?

**Q9.** *(True or false)* `assert()` is a reliable way to validate user input.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** B (Throwable)  
`Throwable` is the root interface of everything that can be thrown.

**Q2.** True  
`finally` always runs, which makes it the place for cleanup.

**Q3.** ba  
The exception is caught and `b` printed, then `finally` prints `a`.

**Q4.** C (The broader type would catch it first)  
`InvalidArgumentException` extends `LogicException`; a broader block first would catch it and the specific block would never run.

**Q5.** A (display_errors off), B (log errors with context), D (keep the previous exception when wrapping)  
Hide details from visitors, log everything and keep the previous exception when wrapping. Showing `getMessage()` to users leaks internals.

**Q6.** third  
The constructor signature is `($message, $code, $previous)`.

**Q7.** The empty catch block swallows the error, hiding the failure and leaving `$data` undefined.  
Handle the failure or let it propagate.

**Q8.** When the failure is an ordinary, expected outcome the caller routinely handles (for example 'not found' in a lookup).  
Exceptions are for conditions that stop an operation from fulfilling its promise.

**Q9.** False  
Assertions can be disabled in production, so they are for internal invariants only.
