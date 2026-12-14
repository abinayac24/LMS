## Learning objectives

By the end of this practice lesson you will be able to:

- refactor verbose property lookups into clean destructuring, optional chaining, and `??`,
- use `Map` and `Set` to solve deduplication, grouping, and lookup tasks in linear time,
- diagnose shallow-spread mutation bugs and `map[key]` usage mistakes.

## Exercise 1 (beginner): Merging defaults with spread

Given `defaults = { retries: 3, timeout: 5000, cache: true }` and `userOpts = { timeout: 0, cache: false }`, merge them so user values win, then print each field via destructuring.

## Exercise 2 (intermediate): Grouping records with Map

Group an array of `{ dept, name }` employees into a `Map` from department name to an array of employee names without using plain objects.

## Exercise 3 (intermediate): Deduplicating tags and finding overlap

Given two blog posts' tag lists (with duplicates), normalize them to lowercase `Set`s and print unique tags and shared tags.

## Exercise 4 (debugging): Mutated nested settings

```js
const base = { host: "localhost", auth: { token: "dev" } };
const copy = { ...base };
copy.auth.token = "prod";
console.log(base.auth.token); // BUG: prints "prod"!
```

Spread `{ ...base }` only copies top-level keys, so `copy.auth` and `base.auth` point to the exact same object. Copy the nested object too (`{ ...base, auth: { ...base.auth } }`) or use `structuredClone(base)`.

## Exercise 5 (advanced): Real-world scenario, feature flag resolver

A web app checks `tenant.flags?.[flag] ?? plan.flags?.[flag] ?? false`. Implement `resolveFlags(tenant, plan, names)` returning a `Map` of resolved boolean values. Using `??` guarantees an enterprise tenant can deliberately disable a beta flag (`false`) even when the base plan defaults it to `true` — something `||` would silently override.

## Self-check challenge

Extend `resolveFlags` with a third fallback layer (`globalDefaults`) and verify that `undefined` at all three levels resolves to `false`.

#### Example: Solutions 1-5: spread, Map grouping, Set overlap, structuredClone and flag resolver

```js
const defaults = { retries: 3, timeout: 5000, cache: true };
const userOpts = { timeout: 0, cache: false };
const merged = { ...defaults, ...userOpts };
const { retries, timeout, cache } = merged;
console.log("Ex1:", retries, timeout, cache);

const staff = [
  { dept: "Eng", name: "Asha" },
  { dept: "Ops", name: "Ben" },
  { dept: "Eng", name: "Cara" },
];
const byDept = new Map();
for (const { dept, name } of staff) {
  if (!byDept.has(dept)) byDept.set(dept, []);
  byDept.get(dept).push(name);
}
console.log("Ex2:", [...byDept.entries()]);

const postA = new Set(["JS", "Node", "js"].map((s) => s.toLowerCase()));
const postB = new Set(["node", "web"].map((s) => s.toLowerCase()));
console.log("Ex3 overlap:", [...postA.intersection(postB)]);

const base = { host: "localhost", auth: { token: "dev" } };
const copy = structuredClone(base);
copy.auth.token = "prod";
console.log("Ex4 base token:", base.auth.token);

function resolveFlags(tenant, plan, names) {
  const out = new Map();
  for (const name of names) {
    out.set(name, tenant?.flags?.[name] ?? plan?.flags?.[name] ?? false);
  }
  return out;
}
const flags = resolveFlags({ flags: { darkMode: false } }, { flags: { darkMode: true, beta: true } }, ["darkMode", "beta", "sso"]);
console.log("Ex5:", [...flags.entries()]);
```

Expected output:

```text
Ex1: 3 0 false
Ex2: [ [ 'Eng', [ 'Asha', 'Cara' ] ], [ 'Ops', [ 'Ben' ] ] ]
Ex3 overlap: [ 'node' ]
Ex4 base token: dev
Ex5: [ [ 'darkMode', false ], [ 'beta', true ], [ 'sso', false ] ]
```

- `structuredClone(base)` performs a true deep clone built into Node.js and modern browsers.
- In Ex5, `tenant.flags.darkMode` is `false`, and `??` preserves `false` instead of falling back to `plan.flags.darkMode`.
