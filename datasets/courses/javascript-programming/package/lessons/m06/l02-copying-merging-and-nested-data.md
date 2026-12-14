## Learning objectives

By the end of this lesson you will be able to:

- copy and merge objects with spread and `Object.assign`,
- update nested data without mutating the original,
- read deeply nested values safely with optional chaining,
- model real records with arrays of objects and objects of arrays.

## Spread for objects

`{ ...a }` copies the own enumerable properties of `a` into a new object. Later properties win:

```js
const defaults = { theme: "light", fontSize: 14 };
const prefs = { fontSize: 16 };
const settings = { ...defaults, ...prefs }; // { theme: "light", fontSize: 16 }
```

This "defaults then overrides" pattern is everywhere: configuration, React state updates, API options.
`Object.assign(target, ...sources)` does the same but writes into `target` (mutating it).

## Shallow means shallow

Spread copies one level. Nested objects and arrays are shared between the copy and the original. To update a nested
value immutably, copy each level on the path:

```js
const updated = {
  ...user,
  address: { ...user.address, city: "Lyon" },
};
```

For a full independent copy use `structuredClone(obj)` (it handles nested objects, arrays, Dates, Maps and Sets;
it cannot copy functions).

## Optional chaining and nullish coalescing

Reading `user.address.city` throws a `TypeError` if `address` is `undefined`. Optional chaining stops at the first
`null`/`undefined` and returns `undefined` instead:

```js
user.address?.city        // undefined if address is missing
user.getName?.()          // calls only if the method exists
orders?.[0]?.total        // works with brackets too
user.address?.city ?? "unknown"   // with a default
```

Use `?.` where a value is genuinely optional. Do not sprinkle it everywhere: hiding a missing value that should
exist makes bugs harder to find.

## Modelling data

Real programs combine arrays and objects:

- **array of objects**: a list of records (orders, users). Process with `map`/`filter`/`reduce`.
- **object (or Map) keyed by id**: fast lookup by key: `usersById[42]`.
- **object containing arrays**: a record with lists (a course with modules).

Converting between them is a daily task: `Object.fromEntries(users.map((u) => [u.id, u]))` builds a lookup table.

## Common mistakes

- **Thinking `{ ...obj }` is a deep copy.**
- **`Object.assign(defaults, prefs)`** modifies `defaults` for every later caller. Use `Object.assign({}, defaults, prefs)`
  or spread.
- **Accessing nested properties of data from outside** (an API, a file) without checking that they exist.

#### Example: Spread, merge and nested updates

```js
const defaults = { theme: "light", fontSize: 14, plugins: ["spell"] };
const prefs = { fontSize: 16 };
const settings = { ...defaults, ...prefs };
console.log(settings);

settings.plugins.push("grammar");
console.log(defaults.plugins);

const user = { name: "Ana", address: { city: "Paris", zip: "75001" } };
const moved = { ...user, address: { ...user.address, city: "Lyon" } };
console.log(user.address.city, moved.address.city, user.address === moved.address);

const deep = structuredClone(defaults);
deep.plugins.push("lint");
console.log(defaults.plugins.length, deep.plugins.length);

const target = { a: 1 };
const result = Object.assign(target, { b: 2 }, { a: 3 });
console.log(target, result === target);
```

Expected output:

```text
{ theme: 'light', fontSize: 16, plugins: [ 'spell' ] }
[ 'spell', 'grammar' ]
Paris Lyon false
2 3
{ a: 3, b: 2 } true
```

- `prefs.fontSize` overrides the default because it comes later.
- `plugins` was copied by reference, so pushing through `settings` also changes `defaults`.
- The nested update copies `user` and `address`; the original keeps "Paris".
- `structuredClone` copied the array as well.
- `Object.assign` mutates and returns its first argument.

#### Example: Optional chaining and lookup tables

```js
const users = [
  { id: 7, name: "Ana", address: { city: "Paris" }, getTitle() { return "Dr"; } },
  { id: 9, name: "Ben" },
];
for (const u of users) {
  const city = u.address?.city ?? "unknown";
  const title = u.getTitle?.() ?? "-";
  console.log(`${u.name}: ${city}, title ${title}`);
}
const byId = Object.fromEntries(users.map((u) => [u.id, u]));
console.log(Object.keys(byId), byId[9].name, byId[3]?.name);

try {
  console.log(users[1].address.city);
} catch (err) {
  console.log(err.constructor.name, "-", err.message);
}
```

Expected output:

```text
Ana: Paris, title Dr
Ben: unknown, title -
[ '7', '9' ] Ben undefined
TypeError - Cannot read properties of undefined (reading 'city')
```

- `u.address?.city` returns `undefined` for Ben instead of throwing; `??` supplies a default.
- `u.getTitle?.()` calls the method only if it exists.
- The lookup table turns ids into keys (as strings).
- Without `?.`, reading a property of `undefined` throws the classic `TypeError`.
