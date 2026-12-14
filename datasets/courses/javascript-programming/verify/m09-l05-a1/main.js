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
