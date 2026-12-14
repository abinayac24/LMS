## Learning objectives

- check your understanding of `node:fs/promises`, `node:path`, `EventEmitter`, and `process`.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* Why should Node.js servers prefer `fs/promises` (`await fs.readFile(...)`) over `fs.readFileSync(...)`?

- A. readFileSync does not support UTF-8
- B. readFileSync blocks the event loop for all concurrent work
- C. fs/promises deletes files faster
- D. readFileSync is removed in Node 22

**Q2.** *(True or false)* Calling `fs.readFile(path)` without an encoding argument returns a `Buffer` rather than a string.

- True
- False

**Q3.** *(Fill in the blank)* In `process.argv`, user-supplied CLI arguments begin at index ______.

**Q4.** *(Multiple choice (one answer))* What happens when an `EventEmitter` emits `'error'` and has zero `'error'` listeners attached?

- A. It is silently ignored
- B. It retries once
- C. Node throws the error as an uncaught exception
- D. It logs a debug message only

**Q5.** *(Find the bug)* Why is `path.join(dir, 'data', 'out.json')` better than `dir + '/data/out.json'`?

**Q6.** *(Multiple choice (one answer))* Which `EventEmitter` method listens for an event at most one time and then unsubscribes itself?

- A. once()
- B. on()
- C. emit()
- D. first()

**Q7.** *(Short answer)* Why is setting `process.exitCode = 1` generally safer than calling `process.exit(1)` immediately?

**Q8.** *(Multiple choice (one answer))* Which `node:os` function returns the operating system's standard temporary directory path?

- A. os.tmpdir()
- B. os.homedir()
- C. path.temp()
- D. fs.tmp()

---

## Answer key

Try every question before reading this part.

**Q1.** B (readFileSync blocks the event loop for all concurrent work)  
Synchronous file I/O blocks the single JavaScript thread and stalls all other concurrent connections.

**Q2.** True  
Pass `'utf8'` as the second argument (or call `.toString('utf8')`) to obtain a decoded string.

**Q3.** `2`  
`process.argv[0]` is the `node` executable and `process.argv[1]` is the script path.

**Q4.** C (Node throws the error as an uncaught exception)  
Node treats an unhandled `'error'` event as an uncaught exception and exits with a failure.

**Q5.** `path.join` normalizes slashes and platform path separators across Windows, macOS, and Linux and avoids duplicate slashes.  
Never hardcode OS-specific separators.

**Q6.** A (once())  
`emitter.once(event, listener)` runs the callback once and removes it automatically.

**Q7.** `process.exit(1)` terminates immediately and can truncate pending async stdout writes or file flushes, whereas `process.exitCode = 1` lets Node exit cleanly once open handles finish.  
Use `process.exitCode` when clean shutdown matters.

**Q8.** A (os.tmpdir())  
`os.tmpdir()` returns the platform temporary folder (e.g., `/tmp` on Linux/macOS or `AppData\Local\Temp` on Windows).
