## Learning objectives

By the end of this practice lesson you will be able to:

- build stateful closure utilities (`makeIdGenerator`, `rateLimiter`, `memoize`),
- fix broken `this` bindings in callbacks and event handlers,
- inspect and share methods cleanly via prototypes.

## Exercise 1 (beginner): Prefixed ID generator

Write `makeIdGen(prefix)` returning a function that produces `prefix-1`, `prefix-2`, etc. on consecutive calls.

## Exercise 2 (intermediate): Function composition & partial application

Write `partial(fn, ...fixedArgs)` returning a wrapper that prepends `fixedArgs` when called with remaining arguments.

## Exercise 3 (intermediate): Safe method binding

Given `const counter = { n: 0, inc() { return ++this.n; } }`, create an array of 3 bound callbacks and run each one via `forEach`.

## Exercise 4 (debugging): Broken loop callback

```js
const fns = [];
for (var i = 0; i < 3; i++) {
  fns.push(() => i);
}
console.log(fns.map((f) => f())); // BUG: prints [3, 3, 3]!
```

Because `var` creates a single function-scoped `i`, all three closures point to the same `i` after the loop finishes at `3`. Replace `var` with `let` so each iteration gets its own lexical `i`.

## Exercise 5 (advanced): Real-world scenario, mini LRU-1 / TTL memo cache

Write `memoWithTTL(fn, ttlMs, nowFn)` where `nowFn` is an injectable clock function (so tests stay deterministic without sleeping!). Cache results for `ttlMs` milliseconds and recompute once expired.

## Self-check challenge

Add an `.invalidate(key)` method or clear expired keys periodically inside `memoWithTTL` so stale entries do not accumulate indefinitely in long-running Node processes. Check that calling `fetchRate("USD")` at `t=1600` after expiry invokes the underlying function cleanly once more, and verify `partial` preserves any extra trailing arguments passed at call time. Notice also how `makeIdGen` encapsulates `seq` completely so no caller can accidentally reset or duplicate IDs.

#### Example: Solutions 1-5: closures, partial, bind, let fix and TTL cache

```js
function makeIdGen(prefix) {
  let seq = 0;
  return () => `${prefix}-${++seq}`;
}
const nextUser = makeIdGen("USR");
console.log("Ex1:", nextUser(), nextUser());

const partial = (fn, ...fixed) => (...rest) => fn(...fixed, ...rest);
const addTax = partial((rate, price) => Number((price * (1 + rate)).toFixed(2)), 0.1);
console.log("Ex2:", addTax(50), addTax(120));

const counter = { n: 0, inc() { return ++this.n; } };
const boundInc = counter.inc.bind(counter);
console.log("Ex3:", [boundInc(), boundInc(), boundInc()]);

const fns = [];
for (let i = 0; i < 3; i++) fns.push(() => i);
console.log("Ex4:", fns.map((f) => f()));

function memoWithTTL(fn, ttlMs, nowFn) {
  const cache = new Map();
  return (key) => {
    const now = nowFn();
    const hit = cache.get(key);
    if (hit && now - hit.at < ttlMs) return hit.value;
    const value = fn(key);
    cache.set(key, { value, at: now });
    return value;
  };
}
let clock = 1000;
const fetchRate = memoWithTTL((cur) => `${cur}@${clock}`, 500, () => clock);
console.log("Ex5 t=1000:", fetchRate("EUR"));
clock = 1200;
console.log("Ex5 t=1200 (cached):", fetchRate("EUR"));
clock = 1600;
console.log("Ex5 t=1600 (expired):", fetchRate("EUR"));
```

Expected output:

```text
Ex1: USR-1 USR-2
Ex2: 55 132
Ex3: [ 1, 2, 3 ]
Ex4: [ 0, 1, 2 ]
Ex5 t=1000: EUR@1000
Ex5 t=1200 (cached): EUR@1000
Ex5 t=1600 (expired): EUR@1600
```

- Injecting `nowFn` keeps time-based logic 100% deterministic in tests.
- At `t=1200` (`200ms < 500ms`), the cached value `EUR@1000` is returned; at `t=1600`, it recomputes `EUR@1600`.
