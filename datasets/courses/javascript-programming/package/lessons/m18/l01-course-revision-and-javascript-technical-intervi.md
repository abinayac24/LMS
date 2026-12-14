## Learning objectives

By the end of this lesson you will be able to:

- connect JavaScript's core mental models across scope/closures, `this`, prototypes, classes, async event loop, and Node/REST architecture,
- answer high-frequency JavaScript interview questions accurately with concise runnable demonstrations,
- apply a pre-merge code-review checklist for reliability, security, and performance.

## Core JavaScript mental models

1. **Values, references, and immutability**: primitives compare by value; objects/arrays compare by reference. Use `const` by default, `{ ...obj }` / `.map` / `.toSorted` for shallow updates, and `structuredClone` for deep copies.
2. **Closures & `this`**: closures capture outer bindings lexically (fixing `var`-in-loop bugs with `let`); regular functions bind `this` at call time (`obj.m()`, `.bind()`), whereas arrows inherit `this` lexically.
3. **Event loop & `async/await`**: synchronous code finishes first, then all microtasks (Promise continuations) drain before the next macrotask (`setTimeout`, I/O). Run independent async work concurrently with `Promise.all` or `Promise.allSettled`.
4. **Defensive boundaries**: validate untrusted JSON/HTTP inputs (`try/catch`, `res.ok`), avoid `innerHTML` XSS on user text (`textContent`), and cover business rules with automated `node:test` suites.

## High-frequency interview topics

Be ready to explain *why* rather than just memorizing syntax: why `let` inside `for` solves closure capture bugs, why `===` avoids surprising coercion like `0 == ""`, how `Promise.all` differs from `Promise.allSettled` when one request fails, and how event delegation (`event.target.closest(...)`) scales dynamic UI lists with a single listener. Practice writing short, pure helper functions on a whiteboard and tracing async execution order step-by-step. Remember that strong senior answers also mention edge cases (`null`/`undefined`, empty arrays, `response.ok`, and cleanup on failure) without needing prompting.

#### Example: Interview mini-drill: closures, event loop order and immutable updates

```js
// 1. Closure counter
function makeCounter(step = 1) {
  let n = 0;
  return () => (n += step);
}
const c = makeCounter(5);
console.log("Counter:", c(), c());

// 2. Non-mutating update & Map grouping
const orders = [
  { id: 1, status: "paid", total: 40 },
  { id: 2, status: "pending", total: 25 },
  { id: 3, status: "paid", total: 60 },
];
const paidTotal = orders.filter((o) => o.status === "paid").reduce((s, o) => s + o.total, 0);
console.log("Paid total:", paidTotal);

// 3. Microtask vs macrotask
setTimeout(() => console.log("Order: macrotask"), 0);
Promise.resolve().then(() => console.log("Order: microtask"));
console.log("Order: sync");
```

Expected output:

```text
Counter: 5 10
Paid total: 100
Order: sync
Order: microtask
Order: macrotask
```

- Demonstrates lexical closure state, pure `filter`/`reduce` aggregation, and microtask-before-macrotask scheduling in 20 lines.
