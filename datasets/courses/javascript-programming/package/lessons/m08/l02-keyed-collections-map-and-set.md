## Learning objectives

By the end of this lesson you will be able to:

- store arbitrary key types and preserve insertion order cleanly with `Map`,
- deduplicate values and compute union/intersection/difference with `Set`,
- choose between plain objects/`Array` and `Map`/`Set` for clarity and performance.

## Why Map and Set exist alongside objects and arrays

Plain objects `{}` convert all non-Symbol keys into strings (`obj[1]` and `obj["1"]` collide!) and inherit keys from `Object.prototype` (such as `"toString"` or `"constructor"`). `Map` solves those problems:

| Feature | Plain Object `{}` | `Map` |
|---|---|---|
| Key types | Strings and Symbols only | Any value (objects, numbers, strings, functions) |
| Size lookup | `Object.keys(o).length` ($O(N)$) | `map.size` ($O(1)$) |
| Prototype collisions | Possible unless `Object.create(null)` | None |
| Iteration | `Object.entries(o)` | Directly iterable (`for (const [k, v] of map)`) |

Similarly, `Set` stores unique values with $O(1)$ average `.has(x)` membership tests — far faster than `arr.includes(x)` ($O(N)$) inside loops. Modern JavaScript (Node 22+) even includes built-in `Set` methods like `.union()`, `.intersection()`, and `.difference()`.

## Real-world application and common mistakes

Rate limiters, in-memory caches, permission checks, and graph adjacency lists rely on `Map` and `Set`. Remember never to access or mutate a `Map` with `map[key] = val` — that sets a plain property on the wrapper object instead of calling `map.set(key, val)` and `map.get(key)`! Also keep in mind that `Map` uses `SameValueZero` equality for keys (meaning two distinct object literals `{ id: 1 }` and `{ id: 1 }` are treated as different keys unless you pass the same object reference, whereas `NaN` equals `NaN`). For `Set`, calling `set.size` gives the count in $O(1)$ without scanning elements.

#### Example: Frequency counting with Map and set algebra with Set

```js
const events = ["login", "view", "login", "purchase", "view", "login"];
const counts = new Map();
for (const ev of events) {
  counts.set(ev, (counts.get(ev) ?? 0) + 1);
}
for (const [ev, n] of counts) {
  console.log(`${ev}: ${n}`);
}

const backend = new Set(["node", "sql", "docker"]);
const fullstack = new Set(["node", "react", "docker"]);
console.log("Common:", [...backend.intersection(fullstack)]);
console.log("Backend only:", [...backend.difference(fullstack)]);
console.log("All unique:", [...backend.union(fullstack)]);
```

Expected output:

```text
login: 3
view: 2
purchase: 1
Common: [ 'node', 'docker' ]
Backend only: [ 'sql' ]
All unique: [ 'node', 'sql', 'docker', 'react' ]
```

- `counts.get(ev) ?? 0` safely handles first-time keys.
- Node 22 supports ES2025 `Set` methods (`intersection`, `difference`, `union`) natively.
