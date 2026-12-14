from h import C, L, M, Q, S, links

L1 = L("The Event Loop, Callbacks and Timers", 45, r"""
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
""", code=[
    C("Event loop order: sync vs microtasks vs setTimeout", r"""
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
""", r"""
1. sync start
2. sync end
3a. microtask 1
3b. microtask 2
4. macrotask (setTimeout 0)
""", r"""
- Synchronous logs (`1`, `2`) run first, then all queued Promise microtasks (`3a`, `3b`) drain before the `setTimeout(..., 0)` macrotask (`4`).
"""),
], links=links("eventloop", "async_traversy"))

L2 = L("Promises: Creation, Chaining and Combinators", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- create Promises (`new Promise((resolve, reject) => ...)`, `Promise.resolve`, `Promise.reject`),
- chain asynchronous transformations with `.then()`, handle failures with `.catch()`, and run cleanup with `.finally()`,
- combine concurrent operations with `Promise.all`, `Promise.allSettled`, `Promise.race`, and `Promise.any`.

## Promise states and chaining

A `Promise` represents an eventual value and is always in one of three states: **pending**, **fulfilled** (with a value), or **rejected** (with a reason/Error). Once settled (fulfilled or rejected), its state can never change again.

Every `.then(fn)` returns a **new Promise** resolved with `fn`'s return value (or chained to a returned Promise!), so you can build flat pipelines instead of nested callbacks, ending with a single `.catch(err)` that catches rejections from any step above it.

## Promise combinators

| Combinator | Resolves when... | Rejects when... | Best for |
|---|---|---|---|
| `Promise.all([...])` | All succeed (returns array of values) | Any single Promise rejects | Parallel independent tasks that all must succeed |
| `Promise.allSettled([...])` | All finish (never rejects!) | Never | Batch jobs where partial failures are reported |
| `Promise.race([...])` | First settles (win or fail) | First settles as rejected | Timeouts (`race([work, timeout])`) |
| `Promise.any([...])` | First **fulfills** | Every Promise rejects (`AggregateError`) | Fastest healthy mirror/replica |

## Real-world application and common mistakes

Data loaders, service health monitors, and API aggregators rely on `Promise.all` and `Promise.allSettled` to avoid slow waterfall waits.

- Forgetting `return` inside `.then(...)`, passing `undefined` down the chain!
- Leaving a rejected Promise without a `.catch()` handler, causing an `UnhandledPromiseRejection` crash in Node.js.
- Wrapping a value that is already a Promise in `new Promise(...)` unnecessarily (the "Promise constructor anti-pattern") instead of returning the existing Promise chain directly.
""", code=[
    C("Promise chaining and Promise.all / Promise.allSettled", r"""
function fetchScore(user, delayMs, fail = false) {
  return new Promise((resolve, reject) => {
    setTimeout(() => {
      if (fail) reject(new Error(`${user} unavailable`));
      else resolve({ user, score: user.length * 10 });
    }, delayMs);
  });
}

Promise.resolve("  Asha  ")
  .then((raw) => raw.trim())
  .then((name) => fetchScore(name, 10))
  .then((res) => console.log("Chained:", res))
  .catch((err) => console.log("Error:", err.message));

Promise.all([fetchScore("Asha", 10), fetchScore("Bilal", 5)])
  .then((results) => console.log("all:", results.map((r) => r.user)));

Promise.allSettled([fetchScore("Cara", 5), fetchScore("Dan", 5, true)])
  .then((outcomes) => {
    for (const o of outcomes) {
      console.log("settled:", o.status, o.status === "fulfilled" ? o.value.user : o.reason.message);
    }
  });
""", r"""
settled: fulfilled Cara
settled: rejected Dan unavailable
all: [ 'Asha', 'Bilal' ]
Chained: { user: 'Asha', score: 40 }
""", r"""
- `Promise.all` preserves input array order (`["Asha", "Bilal"]`) even though Bilal finished in 5ms before Asha's 10ms.
- `Promise.allSettled` reports both `"fulfilled"` and `"rejected"` outcomes without short-circuiting.
"""),
], links=links("promises", "async_fcc"))

PRACTICE = L("Practice: Event Loop and Promises", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- wrap callback-style operations into Promise-returning helpers,
- coordinate parallel tasks and timeouts using `Promise.all`, `Promise.race`, and `Promise.allSettled`,
- fix missing `return` and unhandled-rejection bugs in Promise chains.

## Exercise 1 (beginner): Promisified `delay(ms, value)`

Write `delay(ms, value)` returning a Promise that resolves with `value` after `ms` milliseconds.

## Exercise 2 (intermediate): Timeout wrapper with `Promise.race`

Write `withTimeout(promise, ms)` that rejects with `new Error("Timed out")` if `promise` does not settle within `ms` milliseconds.

## Exercise 3 (intermediate): Retrying a flaky Promise

Write `retry(fn, attempts)` that retries an async function up to `attempts` times before rejecting with the last error.

## Exercise 4 (debugging): Broken Promise chain

```js
Promise.resolve(5)
  .then((n) => { n * 2; }) // BUG: forgot return!
  .then((x) => console.log(x)); // prints undefined
```

Add `return` (`(n) => n * 2`) so the next `.then` receives `10`.

## Exercise 5 (advanced): Real-world scenario, batch health check

Check 3 simulated service endpoints concurrently with `Promise.allSettled`, reporting `"UP"`/`"DOWN"` status for each service without failing the overall report when one is down.

## Self-check challenge

Combine `withTimeout` and `retry` so each attempt in `retry` is bounded by a 25ms timeout, and verify that a service failing twice then succeeding in 5ms still resolves cleanly. Also check what happens when all `Promise.any` inputs reject (`AggregateError`), and verify that `withTimeout` resolves cleanly with the inner value whenever the Promise finishes before the deadline without leaking side effects. Remember to clear real timers in production timeout helpers if long-lived intervals could keep Node alive! Using `timer.unref?.()` or `clearTimeout` inside `.finally(...)` prevents hanging background timers.
""", code=[
    C("Solutions 1-3 & 5: delay, withTimeout, retry and allSettled health check", r"""
const delay = (ms, value) => new Promise((resolve) => setTimeout(() => resolve(value), ms));

function withTimeout(promise, ms) {
  const timer = new Promise((_, reject) => setTimeout(() => reject(new Error("Timed out")), ms));
  return Promise.race([promise, timer]);
}

function retry(fn, attempts) {
  return fn().catch((err) => {
    if (attempts <= 1) throw err;
    return retry(fn, attempts - 1);
  });
}

let tries = 0;
const flaky = () => {
  tries++;
  return tries < 3 ? Promise.reject(new Error(`fail #${tries}`)) : Promise.resolve("recovered!");
};

withTimeout(delay(5, "fast-ok"), 50)
  .then((v) => console.log("Ex2 fast:", v))
  .then(() => withTimeout(delay(50, "slow"), 5))
  .catch((err) => console.log("Ex2 slow:", err.message))
  .then(() => retry(flaky, 4))
  .then((res) => console.log("Ex3 retry:", res, "tries:", tries))
  .then(() => Promise.allSettled([
    delay(5, "auth"),
    Promise.reject(new Error("billing unreachable")),
    delay(5, "search"),
  ]))
  .then((health) => {
    for (const h of health) {
      console.log("Ex5:", h.status === "fulfilled" ? `UP ${h.value}` : `DOWN (${h.reason.message})`);
    }
  });
""", r"""
Ex2 fast: fast-ok
Ex2 slow: Timed out
Ex3 retry: recovered! tries: 3
Ex5: UP auth
Ex5: DOWN (billing unreachable)
Ex5: UP search
""", r"""
- `Promise.race` races `delay(50)` against a `5ms` rejection timer and catches `"Timed out"`.
- `retry` recurses via `.catch(...)` until `flaky` succeeds on attempt 3.
"""),
])

QUIZ = L("Quiz: Event Loop and Promises", 20, r"""
## Learning objectives

- check your understanding of the event loop, microtasks vs macrotasks, Promise states, and combinators.

Answer every question before checking the answer key below.
""", quiz=[
    Q("output", "In what order are `A`, `B`, `C` printed?", "`A C B`",
      "Synchronous `A` runs first, then microtask `C` runs before `setTimeout` macrotask `B`.",
      code="console.log('A');\nsetTimeout(() => console.log('B'), 0);\nPromise.resolve().then(() => console.log('C'));"),
    Q("mcq", "Which combinator waits for all Promises to finish and NEVER rejects even if some fail?", 2,
      "`Promise.allSettled` waits for every Promise and returns `{ status: 'fulfilled'|'rejected', ... }` objects.",
      options=["Promise.all", "Promise.race", "Promise.allSettled", "Promise.any"]),
    Q("truefalse", "Once a Promise has resolved to a value, calling `reject()` inside the same executor changes it to rejected.", False,
      "Promises settle at most once; subsequent `resolve` or `reject` calls are ignored."),
    Q("fill", "What queue holds Promise `.then()` callbacks so they run before the next `setTimeout`?", "microtask queue",
      "The microtask queue is drained completely after the call stack empties and before the next macrotask."),
    Q("debug", "Why does `Promise.resolve(2).then(x => { x + 1; }).then(console.log)` print `undefined`?",
      "The block `{ x + 1; }` has no `return` statement, so the first `.then` resolves to `undefined`.",
      "Use `x => x + 1` or `{ return x + 1; }`."),
    Q("mcq", "Which combinator resolves as soon as the *first* Promise fulfills (ignoring earlier rejections unless all reject)?", 3,
      "`Promise.any` fulfills with the first successful Promise and only rejects with `AggregateError` if every Promise rejects.",
      options=["Promise.all", "Promise.race", "Promise.allSettled", "Promise.any"]),
    Q("short", "Why is blocking the JavaScript call stack with a heavy synchronous loop harmful in both browsers and Node servers?",
      "Because JavaScript runs on one thread; while the call stack is busy, no UI events, timers, microtasks, or other requests can be processed.",
      "Keep CPU-heavy work chunked or offloaded so the event loop stays responsive."),
    Q("truefalse", "In `Promise.all([p1, p2, p3])`, if `p2` rejects, `Promise.all` rejects immediately without waiting for `p1` and `p3` to settle.", True,
      "`Promise.all` fails fast on the first rejection; use `Promise.allSettled` when you need every outcome."),
])

ASSIGN = L("Assignment: Concurrent Task Runner with Promise Combinators", 55, r"""
## Learning objectives

- build a realistic Promise-based job pipeline combining chaining, `Promise.allSettled`, `Promise.race` timeouts, and error aggregation,
- preserve deterministic output ordering across asynchronous completion timings,
- avoid unhandled rejections by handling every branch explicitly.

## Design notes and edge cases

Simulate a job dispatcher `runJobs(jobs, timeoutMs)` where each job has `{ id, delayMs, shouldFail }`. Wrap every job execution in a `Promise.race` timeout guard, run all jobs concurrently via `Promise.allSettled`, and return a structured report `{ succeeded, failed }` ordered cleanly by job ID so callers never depend on unpredictable completion timings.
""", assignment={
    "title": "Concurrent Promise job runner",
    "brief": "Implement a Promise-based concurrent job dispatcher supporting per-job timeouts, simulated failures, and a deterministic summary using `Promise.allSettled`.",
    "requirements": [
        "Implement `executeJob(job)` returning a Promise that resolves `{ id, duration: job.delayMs }` or rejects with an `Error` if `job.shouldFail`.",
        "Implement `withTimeout(promise, timeoutMs, id)` using `Promise.race`.",
        "Run all jobs concurrently with `Promise.allSettled` (zero `async/await` syntax yet — use pure Promises!).",
        "Summarize `{ okCount, failCount, details }` sorted by `id`.",
        "Verify that running `runJobs([], 35)` on an empty job list resolves cleanly to `{ okCount: 0, failCount: 0, details: [] }` without errors or unhandled rejections.",
    ],
    "rubric": [("Promise executor & failure simulation", 20), ("Promise.race timeout wrapper", 25),
               ("Concurrent allSettled dispatch", 25), ("Deterministic sorted summary", 15),
               ("Zero unhandled rejections", 15)],
    "hints": ["Attach `.then(v => ({ id: job.id, ok: true, data: v }), err => ({ id: job.id, ok: false, error: err.message }))` or inspect `allSettled` results in order."],
    "solution": C("Concurrent Promise job runner reference solution", r"""
function executeJob(job) {
  return new Promise((resolve, reject) => {
    setTimeout(() => {
      if (job.shouldFail) reject(new Error(`job ${job.id} crashed`));
      else resolve({ id: job.id, ms: job.delayMs });
    }, job.delayMs);
  });
}

function withTimeout(promise, timeoutMs, id) {
  const timer = new Promise((_, reject) => {
    setTimeout(() => reject(new Error(`job ${id} timed out after ${timeoutMs}ms`)), timeoutMs);
  });
  return Promise.race([promise, timer]);
}

function runJobs(jobs, timeoutMs) {
  const wrapped = jobs.map((j) => withTimeout(executeJob(j), timeoutMs, j.id));
  return Promise.allSettled(wrapped).then((outcomes) => {
    const details = outcomes.map((o, idx) => ({
      id: jobs[idx].id,
      status: o.status,
      info: o.status === "fulfilled" ? `ok (${o.value.ms}ms)` : o.reason.message,
    }));
    const okCount = details.filter((d) => d.status === "fulfilled").length;
    return { okCount, failCount: details.length - okCount, details };
  });
}

const jobs = [
  { id: "J1", delayMs: 10, shouldFail: false },
  { id: "J2", delayMs: 5, shouldFail: true },
  { id: "J3", delayMs: 80, shouldFail: false },
  { id: "J4", delayMs: 15, shouldFail: false },
];

runJobs(jobs, 35).then((report) => {
  console.log(`Summary: ok=${report.okCount}, failed=${report.failCount}`);
  for (const d of report.details) {
    console.log(`  ${d.id}: ${d.status} -> ${d.info}`);
  }
});
""", r"""
Summary: ok=2, failed=2
  J1: fulfilled -> ok (10ms)
  J2: rejected -> job J2 crashed
  J3: rejected -> job J3 timed out after 35ms
  J4: fulfilled -> ok (15ms)
""", r"""
- `J1` and `J4` succeed within 35ms, `J2` fails fast in 5ms, and `J3` (80ms) is caught by the 35ms timeout.
- `Promise.allSettled` keeps results aligned with `jobs[idx]` order regardless of finish order.
"""),
})

MODULE = M("Asynchronous JavaScript: Event Loop and Promises", "The event loop, microtasks vs macrotasks, callbacks, Promises, chaining and Promise combinators.", [
    S("Concepts", "Event loop and Promises.", [L1, L2]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
