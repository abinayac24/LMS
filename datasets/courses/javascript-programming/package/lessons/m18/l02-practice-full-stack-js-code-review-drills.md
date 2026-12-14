## Learning objectives

By the end of this practice lesson you will be able to:

- audit JavaScript functions for `var` closure bugs, missing `await`, unguarded `fetch`, and XSS risks,
- refactor brittle callback/global code into clean, encapsulated, tested modules.

## Five-point review checklist

1. **Strict equality & nullish defaults**: replace `==` with `===` and `||` with `??` when `0`, `false`, or `""` are valid inputs.
2. **Non-mutating arrays**: prefer `.toSorted(...)` and `[...arr]` over in-place `.sort()` on shared state.
3. **Async completeness**: ensure every Promise is `await`ed or returned, never use `forEach(async ...)`, and check `if (!res.ok)` after `fetch`.
4. **Browser security**: never pass unsanitized user strings to `innerHTML`; use `textContent`.
5. **Test isolation**: inject clocks/storage/ports (`listen(0)`) so tests stay fast and deterministic.
6. **Error transparency**: attach context with `new Error(msg, { cause: err })` and never swallow exceptions inside empty `catch {}` blocks.

## Refactoring checklist in action

Look at how `SessionStore` below replaces global `Date.now()` calls and a public object map with a `#sessions` private `Map`, an injected `#nowFn` clock, and automatic expired-token eviction on `verify(token)`. That single design change eliminates flaky `setTimeout` waits from auth unit tests and prevents callers from forging sessions by mutating internal maps directly. Apply the same discipline across every module you build: encapsulate state, validate boundaries, and inject side effects.

## Self-check review exercise

Before reading the capstone, trace what happens in `SessionStore` if `ttlMs` is passed as `0` or negative, and explain why checking `this.#nowFn() > rec.expiresAt` treats `now === expiresAt` as still valid vs `>=` as expired. Also consider adding a `revoke(token)` method that deletes an active session before expiry and returns a boolean indicating whether a live session existed.

#### Example: Refactored async service with injected clock and strict checks

```js
class SessionStore {
  #sessions = new Map();
  #nowFn;
  constructor(nowFn = () => Date.now()) { this.#nowFn = nowFn; }

  issue(userId, ttlMs) {
    const token = `tok_${userId}_${this.#nowFn()}`;
    this.#sessions.set(token, { userId, expiresAt: this.#nowFn() + ttlMs });
    return token;
  }

  verify(token) {
    const rec = this.#sessions.get(token);
    if (!rec || this.#nowFn() > rec.expiresAt) {
      this.#sessions.delete(token);
      return null;
    }
    return rec.userId;
  }
}

let clock = 1000;
const auth = new SessionStore(() => clock);
const tok = auth.issue("u42", 500);
console.log("t=1200:", auth.verify(tok));
clock = 1600;
console.log("t=1600 expired:", auth.verify(tok));
```

Expected output:

```text
t=1200: u42
t=1600 expired: null
```

- Encapsulating `#sessions` and injecting `#nowFn` allows testing token expiration in 0ms without `setTimeout`.
