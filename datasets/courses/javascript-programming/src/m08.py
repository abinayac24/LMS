from h import C, L, M, Q, S, links

L1 = L("Destructuring, Spread, Rest and Modern Operators", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- unpack arrays and objects cleanly using destructuring assignment with defaults and renaming,
- combine, clone, and collect elements with spread (`...`) and rest parameters,
- safely read deeply nested properties with optional chaining (`?.`) and supply defaults with nullish coalescing (`??`).

## Destructuring assignment

Destructuring pulls values out of objects and arrays into local variables in one readable statement instead of repeating `user.profile.name` or `pair[0]`:

- **Object destructuring:** matches property names (`const { name, role = "viewer" } = user;`), and lets you rename variables (`const { id: userId } = user;`).
- **Array destructuring:** matches position (`const [first, , third] = items;`), ideal for swapping variables `[a, b] = [b, a]` or unpacking `Object.entries(obj)` pairs.
- **Function parameter destructuring:** `function connect({ host, port = 5432 } = {})` provides self-documenting named options with defaults, even when called with no arguments.

## Spread, rest, optional chaining and nullish coalescing

The `...` operator expands an iterable or object properties when building a new array/object (`{ ...defaults, ...overrides }`), or gathers trailing items when used on the left-hand side (`const [head, ...tail] = list;`). Remember that spread creates a **shallow** copy: top-level properties are duplicated, while nested objects remain shared.

Optional chaining (`obj?.nested?.value` or `fn?.()`) short-circuits to `undefined` instead of throwing a `TypeError` when an intermediate link is `null` or `undefined`. Pairing it with nullish coalescing (`??`) applies a fallback only for `null`/`undefined`, preserving valid `0`, `false`, and `""` values.

## Real-world application and common mistakes

React/Vue props, Node.js configuration loaders, and REST payload mappers use destructuring and `{ ...base, ...patch }` constantly. A common mistake is destructuring a potentially `undefined` options argument without `= {}`, which throws `TypeError: Cannot destructure property ... of 'undefined'`.
""", code=[
    C("Destructuring, spread/rest, optional chaining and ??", r"""
const config = {
  host: "api.example.com",
  retries: 0,
  tls: { enabled: true },
};

const { host, port = 443, retries, tls: { enabled: tlsOn } } = config;
console.log(`host=${host} port=${port} retries=${retries} tls=${tlsOn}`);

const scores = [98, 85, 79, 74];
const [gold, silver, ...others] = scores;
console.log("Top 2:", gold, silver, "Rest:", others);

function formatUser({ name, city = "Unknown" } = {}) {
  return `${name ?? "Guest"} (${city})`;
}
console.log(formatUser({ name: "Asha", city: "Pune" }));
console.log(formatUser());

const payload = { user: { name: "Leo" } };
console.log("Zip:", payload.user?.address?.zip ?? "N/A");
console.log("Retries kept:", config.retries ?? 3);
""", r"""
host=api.example.com port=443 retries=0 tls=true
Top 2: 98 85 Rest: [ 79, 74 ]
Asha (Pune)
Guest (Unknown)
Zip: N/A
Retries kept: 0
""", r"""
- `tls: { enabled: tlsOn }` unpacks a nested property and renames it in one step.
- Default `= {}` on `formatUser`'s parameter lets `formatUser()` work safely without arguments.
- `config.retries` is `0`, so `?? 3` preserves `0` instead of replacing it.
"""),
], links=links("destructuring", "spread", "rest"))

L2 = L("Keyed Collections: Map and Set", 45, r"""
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
""", code=[
    C("Frequency counting with Map and set algebra with Set", r"""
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
""", r"""
login: 3
view: 2
purchase: 1
Common: [ 'node', 'docker' ]
Backend only: [ 'sql' ]
All unique: [ 'node', 'sql', 'docker', 'react' ]
""", r"""
- `counts.get(ev) ?? 0` safely handles first-time keys.
- Node 22 supports ES2025 `Set` methods (`intersection`, `difference`, `union`) natively.
"""),
], links=links("keyed", "array"))

L3 = L("JavaScript Modules: ES Modules (ESM) vs CommonJS", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- organize code across files using ES module `export` / `import` syntax,
- contrast named exports with default exports and namespace imports,
- explain the differences between browser/standard ES Modules (`.mjs` or `"type": "module"`) and legacy Node CommonJS (`require`/`module.exports`).

## Splitting programs into modules

In modern JavaScript, every file can be its own module with private top-level scope — variables declared inside one module never leak onto the global object. You expose public functions or constants explicitly:

- **Named exports** (`export function add(a, b) { ... }`, imported with `import { add } from "./math.js";`): allow multiple exports per file and enforce exact names (with optional `as` aliasing).
- **Default export** (`export default class Client { ... }`, imported with `import Client from "./client.js";`): one primary export per file. Prefer named exports for libraries so refactoring and auto-imports stay consistent.

## ES Modules vs CommonJS in Node.js

Node.js historically used **CommonJS** (`const fs = require("fs"); module.exports = ...`), which loads synchronously. Today, both browsers and Node.js standardize on **ES Modules** (`import`/`export`), enabled by using `.mjs` extensions or setting `"type": "module"` in `package.json`. Built-in Node modules use the `node:` prefix (`import fs from "node:fs/promises";`) so they can never be confused with npm packages.

## Common mistakes

- Omitting the `.js` file extension in relative ESM imports (`import { x } from "./utils"` fails in Node ESM and browsers; write `"./utils.js"`).
- Mixing `require()` and `import` syntax in the same `.mjs` file (in ESM files, use `import` or `createRequire` if interoperating with legacy packages).
""", code=[
    C("Simulated module boundary pattern and dynamic export inspection", r"""
// In real multi-file ESM:
//   // pricing.mjs
//   export const TAX = 0.08;
//   export function withTax(price) { return +(price * (1 + TAX)).toFixed(2); }
//   // app.mjs
//   import { TAX, withTax } from "./pricing.mjs";

const pricingModule = (() => {
  const TAX = 0.08; // private unless exported
  function withTax(price) {
    return Number((price * (1 + TAX)).toFixed(2));
  }
  return Object.freeze({ TAX, withTax });
})();

const { TAX, withTax } = pricingModule;
console.log("Tax rate:", TAX);
console.log("Price with tax:", withTax(25));
""", r"""
Tax rate: 0.08
Price with tax: 27
""", r"""
- `Object.freeze({ TAX, withTax })` mirrors how an ES module namespace object exposes read-only live bindings while keeping internal helpers private.
"""),
    C("ES Module import/export syntax reference (multi-file)", r"""
// math.mjs
export const PI = 3.14159;
export function circleArea(r) {
  return PI * r * r;
}
export default function describe() {
  return "Geometry helpers";
}

// main.mjs
import describe, { PI, circleArea as area } from "./math.mjs";
console.log(describe(), PI, area(2));
""", None, r"""
- Multi-file ESM layout; run with `node main.mjs` when `math.mjs` and `main.mjs` sit side-by-side.
""", norun="Multi-file ESM snippet across math.mjs and main.mjs; single-file runner executes module pattern above."),
], links=links("modules", "esm", "cjs"))

PRACTICE = L("Practice: Modern Syntax, Map and Set", 55, r"""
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
""", code=[
    C("Solutions 1-5: spread, Map grouping, Set overlap, structuredClone and flag resolver", r"""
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
""", r"""
Ex1: 3 0 false
Ex2: [ [ 'Eng', [ 'Asha', 'Cara' ] ], [ 'Ops', [ 'Ben' ] ] ]
Ex3 overlap: [ 'node' ]
Ex4 base token: dev
Ex5: [ [ 'darkMode', false ], [ 'beta', true ], [ 'sso', false ] ]
""", r"""
- `structuredClone(base)` performs a true deep clone built into Node.js and modern browsers.
- In Ex5, `tenant.flags.darkMode` is `false`, and `??` preserves `false` instead of falling back to `plan.flags.darkMode`.
"""),
])

QUIZ = L("Quiz: Modern ES2015+ Syntax, Map, Set and Modules", 20, r"""
## Learning objectives

- check your understanding of destructuring, spread, optional chaining, `Map`, `Set`, and ES modules.

Answer every question before checking the answer key below.
""", quiz=[
    Q("output", "What does this print?", "`0`", "`??` only triggers for `null` or `undefined`, not `0`.",
      code="const n = 0;\nconsole.log(n ?? 42);"),
    Q("mcq", "Why should you use `map.set(k, v)` instead of `map[k] = v` on a `new Map()`?", 1,
      "`map[k] = v` sets an ordinary object property rather than adding an entry to the Map's key-value store.",
      options=["map[k] throws a SyntaxError", "map[k] does not update map.size or map.get(k)", "map.set only accepts strings", "map[k] is slower"]),
    Q("truefalse", "Object spread `{ ...obj }` creates a deep clone of nested objects inside `obj`.", False,
      "Spread only copies own enumerable properties one level deep; use `structuredClone` for deep cloning."),
    Q("mcq", "What happens when `user` is `{}` and you evaluate `user.profile?.email`?", 2,
      "Optional chaining stops when `user.profile` is `undefined` and returns `undefined` instead of throwing.",
      options=["Throws TypeError", "Returns null", "Returns undefined", "Returns empty string"]),
    Q("fill", "To deep-clone a plain JSON-compatible object tree in modern JavaScript, call `______(obj)`.", "`structuredClone`",
      "`structuredClone` is a standard global in Node 17+ and all modern browsers."),
    Q("debug", "Why does `function show({ host }) { console.log(host); } show();` throw a TypeError?",
      "Calling `show()` passes `undefined`, which cannot be destructured. Provide a default parameter `{ host = 'localhost' } = {}`.",
      "Always give an options object parameter a `= {}` fallback if callers may omit it.",
      code="function show({ host }) { console.log(host); }\nshow();"),
    Q("short", "Give two advantages of `Map` over plain objects `{}` for dynamic key-value dictionaries.",
      "`Map` allows any value type (not just strings) as keys, has $O(1)$ `.size`, and never collides with `Object.prototype` properties.",
      "Iteration order is also consistently preserved via `.entries()`."),
])

ASSIGN = L("Assignment: Inventory & Tag Index with Map and Set", 55, r"""
## Learning objectives

- use `Map`, `Set`, destructuring, spread, and optional chaining in an integrated data-indexing task,
- handle missing nested metadata safely without runtime exceptions,
- produce clean deterministic reports sorted by key.

## Design notes and edge cases

Build an inverted tag index using `Map<string, Set<string>>` (mapping normalized lowercase tag -> set of product SKUs) so duplicate tags on the same product are ignored automatically. When reading nested supplier metadata (`item.supplier?.region ?? "unknown"`), ensure items with missing `supplier` fields never throw `TypeError`. Double-check that querying an unknown tag returns an empty array `[]` cleanly rather than crashing when computing intersections, and verify that updating `discountedP2.price` leaves `bySku.get("P2").price` at `75`.
""", assignment={
    "title": "Inventory and tag index",
    "brief": "Process a product list into a SKU `Map`, a tag-to-SKUs `Map<string, Set<string>>` index, and a regional count report using destructuring, `?.`, and `??`.",
    "requirements": [
        "Load the 4 sample products (some sharing tags, one missing `supplier`) into a `Map` keyed by SKU.",
        "Build a tag index `Map<string, Set<string>>` normalizing tags to lowercase.",
        "Support querying `findByAllTags(tagIndex, requiredTags)` returning matching SKUs in sorted order.",
        "Count products per supplier region safely (`p.supplier?.region ?? 'unassigned'`).",
        "Produce an updated price view for one SKU using object spread without mutating the stored product.",
    ],
    "rubric": [("SKU Map construction", 20), ("Tag-to-Set inverted index", 25),
               ("Multi-tag intersection query", 25), ("Safe region count with ?. and ??", 15),
               ("Immutable spread update & clarity", 15)],
    "hints": ["Start `findByAllTags` from the `Set` of the first required tag and filter SKUs present in every subsequent tag's `Set`."],
    "solution": C("Inventory & tag index reference solution", r"""
const products = [
  { sku: "P1", name: "Mouse", price: 25, tags: ["USB", "desk", "usb"], supplier: { region: "APAC" } },
  { sku: "P2", name: "Keyboard", price: 75, tags: ["usb", "mechanical"], supplier: { region: "EU" } },
  { sku: "P3", name: "Dock", price: 140, tags: ["USB", "video", "desk"] },
  { sku: "P4", name: "Stand", price: 40, tags: ["desk", "ergonomic"], supplier: { region: "APAC" } },
];

const bySku = new Map(products.map((p) => [p.sku, p]));
const tagIndex = new Map();

for (const { sku, tags } of products) {
  for (const raw of tags) {
    const tag = raw.toLowerCase();
    if (!tagIndex.has(tag)) tagIndex.set(tag, new Set());
    tagIndex.get(tag).add(sku);
  }
}

function findByAllTags(index, required) {
  if (required.length === 0) return [];
  const sets = required.map((t) => index.get(t.toLowerCase()) ?? new Set());
  let common = sets[0];
  for (let i = 1; i < sets.length; i++) {
    common = common.intersection(sets[i]);
  }
  return [...common].sort();
}

console.log("USB + desk SKUs:", findByAllTags(tagIndex, ["usb", "desk"]));

const regions = new Map();
for (const p of bySku.values()) {
  const reg = p.supplier?.region ?? "unassigned";
  regions.set(reg, (regions.get(reg) ?? 0) + 1);
}
console.log("Regions:", [...regions.entries()].sort((a, b) => a[0].localeCompare(b[0])));

const discountedP2 = { ...bySku.get("P2"), price: 65 };
console.log("P2 original/updated price:", bySku.get("P2").price, discountedP2.price);
""", r"""
USB + desk SKUs: [ 'P1', 'P3' ]
Regions: [ [ 'APAC', 2 ], [ 'EU', 1 ], [ 'unassigned', 1 ] ]
P2 original/updated price: 75 65
""", r"""
- Normalizing tags to lowercase prevents `"USB"` and `"usb"` from splitting into two separate index buckets.
- `common.intersection(sets[i])` finds SKUs carrying every requested tag cleanly.
"""),
})

MODULE = M("Modern ES2015+ Syntax, Map, Set and Modules", "Destructuring, spread and rest syntax, optional chaining, nullish coalescing, Map, Set and ES modules.", [
    S("Concepts", "Modern syntax, keyed collections and modules.", [L1, L2, L3]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
