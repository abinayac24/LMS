## Learning objectives

By the end of this lesson you will be able to:

- write readable asynchronous functions using `async` and `await`,
- handle rejected Promises cleanly with `try / catch / finally`,
- avoid accidental sequential bottlenecks by running independent awaits concurrently with `Promise.all`.

## How `async` and `await` work

Marking a function `async` makes it **always return a Promise**. Inside an `async` function, `await expr` pauses execution of that function (without blocking the event loop!) until the Promise settles, yielding its resolved value or throwing its rejection error into the surrounding `try/catch`.

## Sequential vs Parallel `await`

A classic performance mistake is awaiting independent network calls one after another:

```js
// Slow: takes 100ms + 100ms = 200ms
const user = await fetchUser(id);
const orders = await fetchOrders(id);

// Fast: takes max(100ms, 100ms) = 100ms
const [user, orders] = await Promise.all([fetchUser(id), fetchOrders(id)]);
```

Use sequential `await` only when step 2 genuinely depends on the output of step 1 (e.g., `const token = await login(); const profile = await fetchProfile(token);`).

## Real-world application and common mistakes

Full-stack web apps, background workers, and CLI tools rely on `async`/`await` for readable control flow across sequential dependencies (`login` -> `fetchProfile`) and `Promise.all` for independent fan-out queries.

- Forgetting `await` before an async helper call -> receiving a pending `Promise { <pending> }` object instead of the data!
- Using `array.forEach(async (item) => { await work(item); })` — `forEach` ignores returned Promises and does NOT wait! Use `for (const item of items) await work(item);` for sequential, or `await Promise.all(items.map(work))` for parallel.
- Wrapping every single `await` in its own tiny `try/catch` instead of grouping logical steps cleanly inside one `try/catch` block.
- Running `await` sequentially inside a `for...of` loop when the iterations are completely independent and could run faster in parallel with `Promise.all` (or bounded concurrency).
- Forgetting that `Promise.all([a, b])` rejects immediately if either `a` or `b` rejects — reach for `Promise.allSettled` whenever partial results are still useful.

#### Example: async/await, try/catch and parallel Promise.all

```js
const delay = (ms, val) => new Promise((r) => setTimeout(() => r(val), ms));

async function fetchProfile(id) {
  if (id <= 0) throw new RangeError("id must be positive");
  return delay(10, { id, name: "Asha" });
}

async function fetchBadges(id) {
  return delay(10, ["early-bird", `user-${id}`]);
}

async function loadDashboard(id) {
  try {
    const [profile, badges] = await Promise.all([fetchProfile(id), fetchBadges(id)]);
    return { ok: true, profile, badges };
  } catch (err) {
    return { ok: false, error: err.message };
  }
}

async function main() {
  console.log(await loadDashboard(7));
  console.log(await loadDashboard(-1));
}
main();
```

Expected output:

```text
{
  ok: true,
  profile: { id: 7, name: 'Asha' },
  badges: [ 'early-bird', 'user-7' ]
}
{ ok: false, error: 'id must be positive' }
```

- `Promise.all` runs `fetchProfile` and `fetchBadges` concurrently, while `try/catch` catches the `RangeError` for `-1`.
