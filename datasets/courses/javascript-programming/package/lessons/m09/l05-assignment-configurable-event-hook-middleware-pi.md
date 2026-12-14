## Learning objectives

- combine closures, private state, `this` binding, and function factories in a realistic middleware utility,
- keep configuration isolated per pipeline instance without global state,
- handle short-circuiting and context passing cleanly.

## Design notes and edge cases

Write `createPipeline()` using closures so each pipeline maintains its own private middleware list (`middlewares`) and call counter (`runCount`) that external callers cannot mutate directly. Include a `use(fn)` method returning the pipeline itself (method chaining!) and a `run(initialCtx)` method executing middlewares sequentially until completion or early stop. Verify that calling `stats()` reports exact totals for both completed and short-circuited requests, and confirm the pipeline rejects unregistered middleware calls cleanly when `middlewares` is empty.

## Assignment: Closure middleware pipeline

Implement a closure-based middleware pipeline (`createPipeline`) with private state, `use()`, `run()`, and a rate-limiter middleware factory.

### Requirements

1. `createPipeline()` returns `{ use, run, stats }` using closures (no `class` or global arrays).
2. `use(fn)` appends a middleware `(ctx, next) => ...` and returns the pipeline object for chaining.
3. `run(ctx)` executes middlewares in order; calling `next()` advances to the next middleware, and omitting `next()` short-circuits cleanly.
4. Build a closure factory `createRateGuard(maxCalls)` returning a middleware that blocks requests (`ctx.blocked = true`) once `maxCalls` is exceeded.
5. Demonstrate chaining `use()` with logging, `createRateGuard(2)`, and handler steps across 3 simulated requests.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Private closure state & chaining | 25 |
| Sequential next() dispatch & short-circuit | 30 |
| Closure rate-guard factory | 25 |
| Stats tracking | 10 |
| Clean test trace | 10 |

### Hints

- Inside `run(ctx)`, write a recursive `dispatch(index)` helper that invokes `middlewares[index](ctx, () => dispatch(index + 1))`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Closure middleware pipeline reference solution

```js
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
```

Expected output:

```text
Request 1: { id: 1, log: [ 'req:1', 'handled' ], status: 200 }
Request 2: { id: 2, log: [ 'req:2', 'handled' ], status: 200 }
Request 3: { id: 3, log: [ 'req:3' ], status: 429, blocked: true }
Pipeline stats: { totalRuns: 3, completedRuns: 2, middlewareCount: 3 }
```

- Requests 1 and 2 pass the rate guard and reach the handler (`status: 200`).
- Request 3 exceeds `maxCalls = 2`, sets `status: 429, blocked: true`, and stops without incrementing `completedRuns`.
