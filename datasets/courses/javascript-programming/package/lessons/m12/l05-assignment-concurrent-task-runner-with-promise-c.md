## Learning objectives

- build a realistic Promise-based job pipeline combining chaining, `Promise.allSettled`, `Promise.race` timeouts, and error aggregation,
- preserve deterministic output ordering across asynchronous completion timings,
- avoid unhandled rejections by handling every branch explicitly.

## Design notes and edge cases

Simulate a job dispatcher `runJobs(jobs, timeoutMs)` where each job has `{ id, delayMs, shouldFail }`. Wrap every job execution in a `Promise.race` timeout guard, run all jobs concurrently via `Promise.allSettled`, and return a structured report `{ succeeded, failed }` ordered cleanly by job ID so callers never depend on unpredictable completion timings.

## Assignment: Concurrent Promise job runner

Implement a Promise-based concurrent job dispatcher supporting per-job timeouts, simulated failures, and a deterministic summary using `Promise.allSettled`.

### Requirements

1. Implement `executeJob(job)` returning a Promise that resolves `{ id, duration: job.delayMs }` or rejects with an `Error` if `job.shouldFail`.
2. Implement `withTimeout(promise, timeoutMs, id)` using `Promise.race`.
3. Run all jobs concurrently with `Promise.allSettled` (zero `async/await` syntax yet — use pure Promises!).
4. Summarize `{ okCount, failCount, details }` sorted by `id`.
5. Verify that running `runJobs([], 35)` on an empty job list resolves cleanly to `{ okCount: 0, failCount: 0, details: [] }` without errors or unhandled rejections.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Promise executor & failure simulation | 20 |
| Promise.race timeout wrapper | 25 |
| Concurrent allSettled dispatch | 25 |
| Deterministic sorted summary | 15 |
| Zero unhandled rejections | 15 |

### Hints

- Attach `.then(v => ({ id: job.id, ok: true, data: v }), err => ({ id: job.id, ok: false, error: err.message }))` or inspect `allSettled` results in order.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Concurrent Promise job runner reference solution

```js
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
```

Expected output:

```text
Summary: ok=2, failed=2
  J1: fulfilled -> ok (10ms)
  J2: rejected -> job J2 crashed
  J3: rejected -> job J3 timed out after 35ms
  J4: fulfilled -> ok (15ms)
```

- `J1` and `J4` succeed within 35ms, `J2` fails fast in 5ms, and `J3` (80ms) is caught by the 35ms timeout.
- `Promise.allSettled` keeps results aligned with `jobs[idx]` order regardless of finish order.
