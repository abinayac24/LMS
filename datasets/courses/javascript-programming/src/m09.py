from h import C, L, M, Q, S, links

L1 = L("Closures and Lexical Scope in Practice", 45, r"""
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
""", code=[
    C("Closure counter, once() wrapper and memoize()", r"""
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
""", r"""
c1: 11 12 c2: 1
Connecting DB...
{ ready: true } { ready: true }
computing 6
computing 7
36 36 49
""", r"""
- `c1` and `c2` each have their own independent `count` binding.
- `initDb()` prints `"Connecting DB..."` only on the first call and returns the cached object afterwards.
- `slowSquare(6)` computes once and hits the closure `Map` on the second call.
"""),
], links=links("closures", "scope"))

L2 = L("The `this` Keyword, call/apply/bind and Prototypes", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- determine what `this` refers to across method calls, plain function calls, `call`/`apply`/`bind`, and arrow functions,
- explain why passing an object's method as a bare callback loses `this` and how `.bind()` or arrow wrappers fix it,
- trace property lookup along JavaScript's prototype chain (`Object.getPrototypeOf`).

## The four rules of `this`

Unlike C++ or Java where `this` is fixed by the class, in JavaScript a regular function's `this` is determined at **call time**:

1. **Method call (`obj.greet()`):** `this` is `obj` (the object before the dot).
2. **Explicit binding (`fn.call(obj, a, b)`, `fn.apply(obj, [a, b])`, `const bound = fn.bind(obj)`):** `this` is `obj`.
3. **Constructor call (`new Foo()`):** `this` is the newly created object linked to `Foo.prototype`.
4. **Bare call (`greet()`):** in strict mode (and ES modules), `this` is `undefined`.

**Arrow functions are different:** an arrow function has **no `this` of its own** — it captures `this` lexically from the enclosing scope! That makes arrow functions ideal for callbacks inside methods (`items.map(x => this.prefix + x)`), and terrible as top-level object methods.

## Prototype inheritance under the hood

Every JavaScript object has an internal `[[Prototype]]` link. When you read `obj.toString()`, JavaScript checks `obj` first; if not found, it walks up the prototype chain (`Array.prototype` -> `Object.prototype` -> `null`). ES2015 `class` syntax (next module) is built directly on top of this prototype mechanism.

## Common mistakes

- Passing `const fn = timer.tick;` as a callback without `.bind(timer)` -> `this` becomes `undefined` inside `tick`.
- Defining object methods with arrow syntax `{ name: "Ada", hi: () => this.name }` -> `this` points to the outer scope, not the object.
""", code=[
    C("this binding rules, bind() and prototype chain inspection", r"""
const service = {
  prefix: "[API]",
  format(msg) {
    return `${this.prefix} ${msg}`;
  },
  formatAll(list) {
    // Arrow preserves service's `this`!
    return list.map((item) => `${this.prefix} ${item}`);
  },
};

console.log(service.format("started"));
console.log(service.formatAll(["ready", "listening"]));

const detached = service.format;
const bound = service.format.bind(service);
console.log("bound:", bound("ok"));
try {
  console.log(detached("oops"));
} catch (err) {
  console.log("detached error:", err.name);
}

// Prototype chain
const proto = { describe() { return `Item:${this.id}`; } };
const item = Object.create(proto);
item.id = 42;
console.log(item.describe(), Object.getPrototypeOf(item) === proto);
""", r"""
[API] started
[ '[API] ready', '[API] listening' ]
bound: [API] ok
undefined oops
Item:42 true
""", r"""
- Calling `detached("oops")` in strict/CJS context where `this` is `undefined` or lacks `prefix` throws or prints `undefined`; `.bind(service)` locks `this` permanently to `service`.
- `Object.create(proto)` links `item` directly to `proto` without a constructor function.
"""),
], links=links("this", "proto"))

PRACTICE = L("Practice: Closures, `this` and Prototypes", 55, r"""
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
""", code=[
    C("Solutions 1-5: closures, partial, bind, let fix and TTL cache", r"""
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
""", r"""
Ex1: USR-1 USR-2
Ex2: 55 132
Ex3: [ 1, 2, 3 ]
Ex4: [ 0, 1, 2 ]
Ex5 t=1000: EUR@1000
Ex5 t=1200 (cached): EUR@1000
Ex5 t=1600 (expired): EUR@1600
""", r"""
- Injecting `nowFn` keeps time-based logic 100% deterministic in tests.
- At `t=1200` (`200ms < 500ms`), the cached value `EUR@1000` is returned; at `t=1600`, it recomputes `EUR@1600`.
"""),
])

QUIZ = L("Quiz: Closures, `this` and Prototypes", 20, r"""
## Learning objectives

- check your understanding of lexical closures, `this` binding rules, `bind`, and prototypes.

Answer every question before checking the answer key below.
""", quiz=[
    Q("output", "What does this print?", "`1 2 1`", "Each call to `make()` creates a separate `n` binding.",
      code="function make(){ let n=0; return ()=>++n; }\nconst a=make(), b=make();\nconsole.log(a(), a(), b());"),
    Q("mcq", "How does an arrow function determine its `this` value?", 2,
      "Arrow functions do not bind their own `this`; they inherit `this` from their enclosing lexical scope.",
      options=["From the object before the dot at call time", "It is always null", "From the enclosing lexical scope where it was defined", "From arguments[0]"]),
    Q("truefalse", "Calling `fn.bind(obj)` invokes `fn` immediately with `this` set to `obj`.", False,
      "`bind` returns a new bound function without calling it yet; `call` and `apply` invoke immediately."),
    Q("debug", "Why does `setTimeout(user.greet, 100)` lose `user` as `this`?",
      "Passing `user.greet` passes only the function reference, detached from `user`. Wrap it `() => user.greet()` or use `user.greet.bind(user)`.",
      "Method syntax only sets `this` when called directly as `obj.method()`."),
    Q("fill", "Which method returns the prototype of an object `x`?", "`Object.getPrototypeOf`",
      "`Object.getPrototypeOf(x)` inspects the `[[Prototype]]` link safely."),
    Q("mcq", "In a `for (var i = 0; i < 3; i++)` loop pushing callbacks `() => i`, what do all callbacks return later?", 1,
      "`var` has function scope (one shared `i`), so every closure reads `3` after the loop ends.",
      options=["0, 1, 2", "3, 3, 3", "undefined, undefined, undefined", "Throws ReferenceError"]),
    Q("short", "Name one practical risk of holding large objects inside long-lived closures.",
      "Variables referenced by an active closure cannot be garbage-collected until the closure itself becomes unreachable, potentially retaining unexpected memory.",
      "Avoid capturing large buffers when you only need a small field from them."),
    Q("mcq", "What does `fn.call(obj, 1, 2)` do?", 0,
      "`call` invokes `fn` immediately with `this` set to `obj` and passes `1` and `2` as positional arguments.",
      options=["Invokes fn immediately with this=obj and args 1, 2", "Returns a new bound function without calling it", "Attaches fn to obj.prototype", "Creates a new class instance"]),
])

ASSIGN = L("Assignment: Configurable Event-Hook Middleware Pipeline", 55, r"""
## Learning objectives

- combine closures, private state, `this` binding, and function factories in a realistic middleware utility,
- keep configuration isolated per pipeline instance without global state,
- handle short-circuiting and context passing cleanly.

## Design notes and edge cases

Write `createPipeline()` using closures so each pipeline maintains its own private middleware list (`middlewares`) and call counter (`runCount`) that external callers cannot mutate directly. Include a `use(fn)` method returning the pipeline itself (method chaining!) and a `run(initialCtx)` method executing middlewares sequentially until completion or early stop. Verify that calling `stats()` reports exact totals for both completed and short-circuited requests, and confirm the pipeline rejects unregistered middleware calls cleanly when `middlewares` is empty.
""", assignment={
    "title": "Closure middleware pipeline",
    "brief": "Implement a closure-based middleware pipeline (`createPipeline`) with private state, `use()`, `run()`, and a rate-limiter middleware factory.",
    "requirements": [
        "`createPipeline()` returns `{ use, run, stats }` using closures (no `class` or global arrays).",
        "`use(fn)` appends a middleware `(ctx, next) => ...` and returns the pipeline object for chaining.",
        "`run(ctx)` executes middlewares in order; calling `next()` advances to the next middleware, and omitting `next()` short-circuits cleanly.",
        "Build a closure factory `createRateGuard(maxCalls)` returning a middleware that blocks requests (`ctx.blocked = true`) once `maxCalls` is exceeded.",
        "Demonstrate chaining `use()` with logging, `createRateGuard(2)`, and handler steps across 3 simulated requests.",
    ],
    "rubric": [("Private closure state & chaining", 25), ("Sequential next() dispatch & short-circuit", 30),
               ("Closure rate-guard factory", 25), ("Stats tracking", 10), ("Clean test trace", 10)],
    "hints": ["Inside `run(ctx)`, write a recursive `dispatch(index)` helper that invokes `middlewares[index](ctx, () => dispatch(index + 1))`."],
    "solution": C("Closure middleware pipeline reference solution", r"""
function createPipeline() {
  const middlewares = [];
  let totalRuns = 0;
  let completedRuns = 0;

  const api = {
    use(fn) {
      middlewares.push(fn);
      return api;
    },
    run(ctx) {
      totalRuns++;
      function dispatch(idx) {
        if (idx >= middlewares.length) {
          completedRuns++;
          return;
        }
        middlewares[idx](ctx, () => dispatch(idx + 1));
      }
      dispatch(0);
      return ctx;
    },
    stats() {
      return { totalRuns, completedRuns, middlewareCount: middlewares.length };
    },
  };
  return api;
}

function createRateGuard(maxCalls) {
  let count = 0;
  return (ctx, next) => {
    count++;
    if (count > maxCalls) {
      ctx.status = 429;
      ctx.blocked = true;
      return; // short-circuit: do not call next()
    }
    next();
  };
}

const app = createPipeline()
  .use((ctx, next) => {
    ctx.log.push(`req:${ctx.id}`);
    next();
  })
  .use(createRateGuard(2))
  .use((ctx, next) => {
    ctx.status = 200;
    ctx.log.push("handled");
    next();
  });

for (let id = 1; id <= 3; id++) {
  const res = app.run({ id, log: [] });
  console.log(`Request ${id}:`, res);
}
console.log("Pipeline stats:", app.stats());
""", r"""
Request 1: { id: 1, log: [ 'req:1', 'handled' ], status: 200 }
Request 2: { id: 2, log: [ 'req:2', 'handled' ], status: 200 }
Request 3: { id: 3, log: [ 'req:3' ], status: 429, blocked: true }
Pipeline stats: { totalRuns: 3, completedRuns: 2, middlewareCount: 3 }
""", r"""
- Requests 1 and 2 pass the rate guard and reach the handler (`status: 200`).
- Request 3 exceeds `maxCalls = 2`, sets `status: 429, blocked: true`, and stops without incrementing `completedRuns`.
"""),
})

MODULE = M("Closures, `this` Binding and Prototypes", "Lexical closures, private state factories, this rules, bind/call/apply and JavaScript's prototype chain.", [
    S("Concepts", "Closures, this and prototypes.", [L1, L2]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
