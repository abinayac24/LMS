## Learning objectives

By the end of this lesson you will be able to:

- explain how single-threaded JavaScript handles non-blocking I/O via the **call stack**, **task (macrotask) queue**, and **microtask queue**,
- predict the execution order of synchronous code, `Promise.resolve().then(...)` (microtasks), and `setTimeout(..., 0)` (macrotasks),
- recognize "callback hell" and convert error-first Node callbacks into clean Promises.

## Single thread, non-blocking concurrency

JavaScript executes your code on **one main call stack**: two JS functions never interrupt each other mid-line. When you start a timer (`setTimeout`), network call, or file read, the host environment (browser or Node.js libuv) performs the wait outside the JS stack and enqueues a callback once ready.

Order of execution after the current synchronous script finishes:
1. Drain the entire **microtask queue** (Promise `.then`/`.catch`/`.finally` continuations, `queueMicrotask`).
2. Take **one** task from the **macrotask queue** (`setTimeout`, `setInterval`, I/O events), run it to completion, then drain all microtasks again before the next macrotask!

## Error-first callbacks vs Promises

Older Node APIs used the convention `(err, result) => { ... }`. Nesting several async steps led to deeply indented "callback hell" and duplicated error handling. Promises flatten that chain and centralize error recovery.

## Real-world application and common mistakes

Every interactive browser UI, Node.js web server, and CLI file utility relies on the event loop to stay responsive while waiting on disk or network I/O.

- Assuming `setTimeout(fn, 0)` runs *before* resolved Promise `.then()` callbacks — microtasks always run first!
- Blocking the main thread with a long synchronous `while` loop (`while (Date.now() < end) {}`), which freezes timers, UI rendering, and incoming HTTP requests alike.
- Calling `setTimeout(fn, 100)` expecting exact 100.0ms precision: timers specify a **minimum** wait, never an exact interrupt time, because queued microtasks and active stack frames must finish first.

#### Example: Event loop order: sync vs microtasks vs setTimeout

```js
console.log("1. sync start");

setTimeout(() => {
  console.log("4. macrotask (setTimeout 0)");
}, 0);

Promise.resolve()
  .then(() => {
    console.log("3a. microtask 1");
  })
  .then(() => {
    console.log("3b. microtask 2");
  });

console.log("2. sync end");
```

Expected output:

```text
1. sync start
2. sync end
3a. microtask 1
3b. microtask 2
4. macrotask (setTimeout 0)
```

- Synchronous logs (`1`, `2`) run first, then all queued Promise microtasks (`3a`, `3b`) drain before the `setTimeout(..., 0)` macrotask (`4`).
