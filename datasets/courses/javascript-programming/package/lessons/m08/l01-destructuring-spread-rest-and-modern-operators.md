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

#### Example: Destructuring, spread/rest, optional chaining and ??

```js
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
```

Expected output:

```text
host=api.example.com port=443 retries=0 tls=true
Top 2: 98 85 Rest: [ 79, 74 ]
Asha (Pune)
Guest (Unknown)
Zip: N/A
Retries kept: 0
```

- `tls: { enabled: tlsOn }` unpacks a nested property and renames it in one step.
- Default `= {}` on `formatUser`'s parameter lets `formatUser()` work safely without arguments.
- `config.retries` is `0`, so `?? 3` preserves `0` instead of replacing it.
