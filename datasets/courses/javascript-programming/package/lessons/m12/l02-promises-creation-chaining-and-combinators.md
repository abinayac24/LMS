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

#### Example: Promise chaining and Promise.all / Promise.allSettled

```js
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
```

Expected output:

```text
settled: fulfilled Cara
settled: rejected Dan unavailable
all: [ 'Asha', 'Bilal' ]
Chained: { user: 'Asha', score: 40 }
```

- `Promise.all` preserves input array order (`["Asha", "Bilal"]`) even though Bilal finished in 5ms before Asha's 10ms.
- `Promise.allSettled` reports both `"fulfilled"` and `"rejected"` outcomes without short-circuiting.
