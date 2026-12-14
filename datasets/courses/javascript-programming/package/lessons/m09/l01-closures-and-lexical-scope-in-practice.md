## Learning objectives

By the end of this lesson you will be able to:

- explain how a closure captures variables from its enclosing lexical scope by reference (live binding),
- use closures to create private state, factories, memoization caches, and debounced/throttled helpers,
- diagnose classic `var`-in-loop closure bugs and fix them with `let`.

## How closures work

Whenever an inner function is returned or passed out of an outer function, JavaScript keeps the outer variables referenced by that inner function alive in memory. This bundle of **function + preserved lexical environment** is a **closure**.

Closures capture **bindings** (variables), not snapshots of values at creation time. That means two closures created in the same scope share and see updates to the same `let` variable, whereas a `let` loop variable gets a fresh binding per iteration (unlike `var`, which created a single shared function-scoped variable).

## Real-world patterns powered by closures

1. **Private state without classes:** `createCounter()` exposes `{ inc, value }` while hiding `count` completely from external tampering.
2. **Memoization:** wrap an expensive pure function with a `Map` cache held in an enclosing closure so repeated inputs return in $O(1)$.
3. **Once / rate-limit wrappers:** guard an initialization function so it executes at most once even if called from multiple UI components.

## Common mistakes

- Accidentally retaining huge arrays or DOM trees inside a closure long after they are needed, causing memory leaks.
- Using `var` inside a `for` loop with callbacks (every callback sees the final loop value). Always use `let` or `const`.
- Re-creating identical helper closures inside tight render loops unnecessarily when a module-level pure function would suffice.

#### Example: Closure counter, once() wrapper and memoize()

```js
function createCounter(start = 0) {
  let count = start;
  return {
    inc: () => ++count,
    dec: () => --count,
    value: () => count,
  };
}

const c1 = createCounter(10);
const c2 = createCounter(0);
console.log("c1:", c1.inc(), c1.inc(), "c2:", c2.inc());

function once(fn) {
  let called = false;
  let result;
  return (...args) => {
    if (!called) {
      called = true;
      result = fn(...args);
    }
    return result;
  };
}
const initDb = once(() => {
  console.log("Connecting DB...");
  return { ready: true };
});
console.log(initDb(), initDb());

function memoize(fn) {
  const cache = new Map();
  return (arg) => {
    if (cache.has(arg)) return cache.get(arg);
    const val = fn(arg);
    cache.set(arg, val);
    return val;
  };
}
const slowSquare = memoize((n) => {
  console.log(`computing ${n}`);
  return n * n;
});
console.log(slowSquare(6), slowSquare(6), slowSquare(7));
```

Expected output:

```text
c1: 11 12 c2: 1
Connecting DB...
{ ready: true } { ready: true }
computing 6
computing 7
36 36 49
```

- `c1` and `c2` each have their own independent `count` binding.
- `initDb()` prints `"Connecting DB..."` only on the first call and returns the cached object afterwards.
- `slowSquare(6)` computes once and hits the closure `Map` on the second call.
