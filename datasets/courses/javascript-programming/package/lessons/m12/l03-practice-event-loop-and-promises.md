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

#### Example: Solutions 1-3 & 5: delay, withTimeout, retry and allSettled health check

```js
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
```

Expected output:

```text
Ex2 fast: fast-ok
Ex2 slow: Timed out
Ex3 retry: recovered! tries: 3
Ex5: UP auth
Ex5: DOWN (billing unreachable)
Ex5: UP search
```

- `Promise.race` races `delay(50)` against a `5ms` rejection timer and catches `"Timed out"`.
- `retry` recurses via `.catch(...)` until `flaky` succeeds on attempt 3.
