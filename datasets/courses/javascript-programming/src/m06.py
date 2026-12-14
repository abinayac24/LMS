from h import C, L, Q, S, M, links

L1 = L("Objects: Properties, Methods and Iteration", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- create objects with literals and read, add, change and delete properties,
- use dot and bracket notation, computed keys and shorthand properties,
- write methods and use `this` inside them,
- iterate with `Object.keys`, `Object.values` and `Object.entries`, and test for properties.

## Object literals

An **object** is a collection of named values called **properties**. Each property has a **key** (a string or
symbol) and a value of any type.

```js
const book = {
  title: "Dune",
  author: "Frank Herbert",
  year: 1965,
  tags: ["sci-fi", "classic"],
  "page count": 412,          // keys with spaces need quotes
};
```

## Reading and writing properties

- **Dot notation**: `book.title`. The key must be a valid identifier written in the code.
- **Bracket notation**: `book["page count"]` or `book[key]` where `key` is a variable. Use it for unusual keys and
  dynamic keys.
- Reading a missing property gives `undefined`.
- Assigning creates or overwrites: `book.rating = 4.5`.
- `delete book.rating` removes a property.

## Shorthand and computed keys

```js
const name = "Ana";
const age = 30;
const person = { name, age };                // same as { name: name, age: age }
const field = "email";
const record = { [field]: "ana@example.com" }; // computed key: { email: ... }
```

## Methods and `this`

A property whose value is a function is a **method**. The shorthand `greet() { ... }` defines one. Inside a method
called as `obj.method()`, `this` is `obj`. Module 9 covers `this` in depth; for now: call methods with a dot and do
not write them as arrow functions if they need `this`.

## Testing for properties

- `"key" in obj` is true if the property exists (own or inherited).
- `Object.hasOwn(obj, "key")` is true only for the object's own property.
- `obj.key !== undefined` fails when a property exists with the value `undefined`.

## Iterating

| Expression | Gives |
|---|---|
| `Object.keys(obj)` | array of own keys |
| `Object.values(obj)` | array of own values |
| `Object.entries(obj)` | array of `[key, value]` pairs |
| `Object.fromEntries(pairs)` | object from pairs (the reverse) |

Combined with `for...of` and array methods, these are the standard way to loop over and transform objects:
`Object.fromEntries(Object.entries(prices).map(([k, v]) => [k, v * 1.1]))` raises every price by 10%.

Keys keep insertion order, except that integer-like keys (`"1"`, `"42"`) come first in ascending order.

## Objects are references

Like arrays, objects are compared and passed by reference. `{ a: 1 } === { a: 1 }` is false. Copy with spread
(`{ ...obj }`, shallow), `Object.assign({}, obj)` or `structuredClone(obj)` (deep).

## Freezing

`Object.freeze(obj)` makes an object's own properties read-only (shallow). In non-strict code writes are silently
ignored; in strict mode (and in classes and ES modules) they throw a `TypeError`.

## Common mistakes

- **Using dot notation with a variable**: `obj.key` reads the property literally named "key"; use `obj[key]`.
- **Arrow functions as methods** that use `this`.
- **Comparing objects with `===`** to check equal contents.
- **Forgetting that a shallow copy shares nested objects.**
""", code=[
    C("Creating, reading and changing an object", r"""
const book = {
  title: "Dune",
  author: "Frank Herbert",
  year: 1965,
  tags: ["sci-fi", "classic"],
  "page count": 412,
};
console.log(book.title, book["page count"], book.publisher);
book.rating = 4.5;
book.year = 1966;
delete book.tags;
console.log(book);

const field = "author";
console.log(book[field], book.field);

const name = "Ana";
const age = 30;
const key = "email";
const person = { name, age, [key]: "ana@example.com" };
console.log(person);
console.log("age" in person, Object.hasOwn(person, "toString"), "toString" in person);
""", r"""
Dune 412 undefined
{
  title: 'Dune',
  author: 'Frank Herbert',
  year: 1966,
  'page count': 412,
  rating: 4.5
}
Frank Herbert undefined
{ name: 'Ana', age: 30, email: 'ana@example.com' }
true false true
""", r"""
- Missing properties read as `undefined`.
- Node.js prints larger objects on several lines; keys that are not identifiers are shown quoted.
- `book.field` looks for a property literally called "field".
- `toString` is inherited from `Object.prototype`, so `in` finds it but `Object.hasOwn` does not.
"""),
    C("Methods, iteration and transformation", r"""
const account = {
  owner: "Ravi",
  balance: 100,
  deposit(amount) {
    this.balance += amount;
    return this.balance;
  },
  describe() {
    return `${this.owner} has ${this.balance}`;
  },
};
account.deposit(50);
console.log(account.describe());

const prices = { tea: 2, coffee: 3, cake: 4.5 };
for (const [item, price] of Object.entries(prices)) {
  console.log(`${item}: ${price.toFixed(2)}`);
}
console.log(Object.keys(prices), Object.values(prices));
const raised = Object.fromEntries(Object.entries(prices).map(([k, v]) => [k, Math.round(v * 110) / 100]));
console.log(raised);

const order = { z: 1, 10: "ten", a: 2, 2: "two" };
console.log(Object.keys(order));

const frozen = Object.freeze({ level: 1 });
frozen.level = 2;
console.log(frozen.level);
""", r"""
Ravi has 150
tea: 2.00
coffee: 3.00
cake: 4.50
[ 'tea', 'coffee', 'cake' ] [ 2, 3, 4.5 ]
{ tea: 2.2, coffee: 3.3, cake: 4.95 }
[ '2', '10', 'z', 'a' ]
1
""", r"""
- `this` inside `deposit` and `describe` is `account` because they are called as `account.method()`.
- `Object.entries` + destructuring is the idiomatic loop over an object.
- `fromEntries` turns the transformed pairs back into an object.
- Integer-like keys are listed first in numeric order, then string keys in insertion order.
- Writing to a frozen object is silently ignored in this (non-strict) script.
"""),
], links=links("objects"))

L2 = L("Copying, Merging and Nested Data", 40, r"""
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
""", code=[
    C("Spread, merge and nested updates", r"""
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
""", r"""
{ theme: 'light', fontSize: 16, plugins: [ 'spell' ] }
[ 'spell', 'grammar' ]
Paris Lyon false
2 3
{ a: 3, b: 2 } true
""", r"""
- `prefs.fontSize` overrides the default because it comes later.
- `plugins` was copied by reference, so pushing through `settings` also changes `defaults`.
- The nested update copies `user` and `address`; the original keeps "Paris".
- `structuredClone` copied the array as well.
- `Object.assign` mutates and returns its first argument.
"""),
    C("Optional chaining and lookup tables", r"""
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
""", r"""
Ana: Paris, title Dr
Ben: unknown, title -
[ '7', '9' ] Ben undefined
TypeError - Cannot read properties of undefined (reading 'city')
""", r"""
- `u.address?.city` returns `undefined` for Ben instead of throwing; `??` supplies a default.
- `u.getTitle?.()` calls the method only if it exists.
- The lookup table turns ids into keys (as strings).
- Without `?.`, reading a property of `undefined` throws the classic `TypeError`.
"""),
], links=links("objects", "spread"))

L3 = L("JSON: Serialising and Parsing Data", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain what JSON is and how it differs from JavaScript object literals,
- convert values to JSON with `JSON.stringify`, including pretty printing and filtering,
- parse JSON with `JSON.parse` and handle invalid input,
- deal with dates and other values JSON cannot represent.

## What JSON is

**JSON** (JavaScript Object Notation) is a text format for data. It looks like JavaScript literals but is stricter:

| JSON rule | Example |
|---|---|
| keys must be double-quoted strings | `{"name": "Ana"}` |
| strings use double quotes only | `"text"` |
| values: string, number, boolean, null, object, array | no `undefined`, functions, dates, `NaN` |
| no trailing commas, no comments | `[1, 2]` not `[1, 2,]` |

JSON is the most common format for web APIs, configuration files and storing data in `localStorage`, and is
supported by nearly every language.

## `JSON.stringify`

`JSON.stringify(value, replacer, space)`:

- Converts a value to a JSON string.
- `space` (a number or string) pretty-prints with indentation: `JSON.stringify(obj, null, 2)`.
- `replacer` may be an array of keys to keep, or a function `(key, value) => newValue`.
- Properties with `undefined` or function values are **skipped**; in arrays they become `null`.
- `NaN` and `Infinity` become `null`.
- A `Date` becomes its ISO string (through its `toJSON` method).
- A `Map` or `Set` becomes `{}`; convert them first (`Object.fromEntries(map)`, `[...set]`).
- Circular references throw a `TypeError`.

## `JSON.parse`

`JSON.parse(text, reviver)` turns JSON text into values. Invalid JSON throws a `SyntaxError`, so wrap parsing of
external data in `try...catch`. The optional `reviver(key, value)` can transform values while parsing, for example
turn ISO date strings back into `Date` objects.

Parsing gives plain data: no methods, no class instances, no dates. If your program needs those, rebuild them after
parsing.

## A round trip

`JSON.parse(JSON.stringify(obj))` was the old way to deep-copy plain data. It loses `undefined`, functions, dates
(they become strings) and fails on cycles. Prefer `structuredClone` for copying; use JSON for **exchanging** data.

## Common mistakes

- **Writing JSON with single quotes or unquoted keys.**
- **Parsing user-supplied text without `try...catch`.**
- **Expecting dates to come back as `Date` objects** after a round trip.
- **Calling `JSON.parse` on something that is already an object** (`JSON.parse(obj)` converts it to the string
  `"[object Object]"` first and throws).
""", code=[
    C("stringify: compact, pretty and filtered", r"""
const order = {
  id: 1001,
  customer: "Ana",
  items: [{ sku: "A1", qty: 2 }, { sku: "B7", qty: 1 }],
  paid: true,
  note: undefined,
  total: NaN,
  createdAt: new Date(Date.UTC(2026, 0, 15, 9, 30)),
  format() { return "order"; },
};
console.log(JSON.stringify(order));
console.log(JSON.stringify({ id: order.id, items: order.items }, null, 2));
console.log(JSON.stringify(order, ["id", "customer"]));
console.log(JSON.stringify(order, (key, value) => (key === "customer" ? value.toUpperCase() : value), 0).slice(0, 27));
console.log(JSON.stringify([1, undefined, () => 1]));
console.log(JSON.stringify(new Map([["a", 1]])), JSON.stringify(Object.fromEntries(new Map([["a", 1]]))));
""", r"""
{"id":1001,"customer":"Ana","items":[{"sku":"A1","qty":2},{"sku":"B7","qty":1}],"paid":true,"total":null,"createdAt":"2026-01-15T09:30:00.000Z"}
{
  "id": 1001,
  "items": [
    {
      "sku": "A1",
      "qty": 2
    },
    {
      "sku": "B7",
      "qty": 1
    }
  ]
}
{"id":1001,"customer":"Ana"}
{"id":1001,"customer":"ANA"
[1,null,null]
{} {"a":1}
""", r"""
- `note` (undefined) and `format` (function) are left out; `NaN` becomes `null`; the date becomes an ISO string.
  `Date.UTC` makes the date independent of the computer's time zone.
- `null, 2` pretty-prints with two-space indentation.
- An array replacer keeps only the listed keys.
- A function replacer can transform values; `slice(0, 27)` just shortens the printed line.
- In arrays, unsupported values become `null`; a `Map` must be converted to an object first.
"""),
    C("parse: reviver and safe parsing", r"""
const text = '{"name":"Ana","joined":"2026-03-01T00:00:00.000Z","scores":[7,9]}';
const plain = JSON.parse(text);
console.log(typeof plain.joined, plain.scores[1]);

const revived = JSON.parse(text, (key, value) => (key === "joined" ? new Date(value) : value));
console.log(revived.joined instanceof Date, revived.joined.getUTCFullYear());

function safeParse(input) {
  try {
    return { ok: true, value: JSON.parse(input) };
  } catch (err) {
    return { ok: false, error: err.name };
  }
}
console.log(safeParse('{"a": 1}'));
console.log(safeParse("{'a': 1}"));
console.log(safeParse('[1, 2,]'));
console.log(safeParse("null"));
""", r"""
string 9
true 2026
{ ok: true, value: { a: 1 } }
{ ok: false, error: 'SyntaxError' }
{ ok: false, error: 'SyntaxError' }
{ ok: true, value: null }
""", r"""
- Without a reviver the date stays a string.
- The reviver turns the `joined` value into a `Date`.
- Single quotes and trailing commas are invalid JSON and throw `SyntaxError`; `"null"` is valid JSON.
- Returning `{ ok, value }` / `{ ok, error }` is a simple pattern for code that must not crash on bad input.
"""),
], links=links("json", "objects"))

PRACTICE = L("Practice: Objects and JSON", 50, r"""
## Learning objectives

- practise modelling, transforming and serialising data with objects.

## Exercise 1 (beginner): Contact card

Create a `contact` object with name, phone and an `emails` array, add a `company` property, remove `phone`, and print
each property with `Object.entries`.

## Exercise 2 (intermediate): Invert a dictionary

Given `{ en: "hello", fr: "bonjour", es: "hola" }`, build `{ hello: "en", bonjour: "fr", hola: "es" }` with
`Object.entries`, `map` and `Object.fromEntries`.

## Exercise 3 (intermediate): Group by

Write `groupBy(list, keyFn)` that returns an object mapping each key to an array of items. Group
`["apple", "avocado", "banana", "blueberry", "cherry"]` by first letter. (Modern runtimes also offer
`Object.groupBy`; write your own first.)

## Exercise 4 (debugging)

```js
const settings = JSON.parse("{theme: 'dark'}");
const key = "theme";
console.log(settings.key);
```

Two problems: the text is not valid JSON (unquoted key, single quotes), so `JSON.parse` throws `SyntaxError`; and
`settings.key` reads a property named "key". Use `'{"theme": "dark"}'` and `settings[key]`.

## Exercise 5 (advanced): Real-world scenario, merging a configuration

An application has default settings, a settings file (JSON text) and command-line overrides. Merge them so that
nested `database` settings merge too (not replaced wholesale), handle an invalid settings file by falling back to
defaults with a warning, and print the final configuration as pretty JSON.
""", code=[
    C("Solution 1: contact card", r"""
const contact = { name: "Mei", phone: "555-0101", emails: ["mei@example.com"] };
contact.company = "Northwind";
delete contact.phone;
for (const [key, value] of Object.entries(contact)) {
  console.log(`${key}: ${Array.isArray(value) ? value.join(", ") : value}`);
}
""", r"""
name: Mei
emails: mei@example.com
company: Northwind
""", r"""
- Deleting `phone` removes it from the iteration; `company` was added last, so it is listed last.
"""),
    C("Solution 2: invert a dictionary", r"""
const greetings = { en: "hello", fr: "bonjour", es: "hola" };
const inverted = Object.fromEntries(Object.entries(greetings).map(([lang, word]) => [word, lang]));
console.log(inverted);
""", r"""
{ hello: 'en', bonjour: 'fr', hola: 'es' }
""", r"""
- Swapping each pair and rebuilding the object is a one-line transformation.
"""),
    C("Solution 3: groupBy", r"""
function groupBy(list, keyFn) {
  const groups = {};
  for (const item of list) {
    const key = keyFn(item);
    (groups[key] ??= []).push(item);
  }
  return groups;
}
const fruits = ["apple", "avocado", "banana", "blueberry", "cherry"];
console.log(groupBy(fruits, (f) => f[0]));
console.log(groupBy([1, 2, 3, 4, 5, 6], (n) => (n % 2 === 0 ? "even" : "odd")));
""", r"""
{
  a: [ 'apple', 'avocado' ],
  b: [ 'banana', 'blueberry' ],
  c: [ 'cherry' ]
}
{ odd: [ 1, 3, 5 ], even: [ 2, 4, 6 ] }
""", r"""
- `groups[key] ??= []` creates the array the first time a key is seen and returns it, so `.push` works in one line.
"""),
    C("Solution 4: fixed settings", r"""
const settings = JSON.parse('{"theme": "dark"}');
const key = "theme";
console.log(settings[key]);
""", r"""
dark
""", r"""
- Valid JSON uses double quotes around keys and strings.
"""),
    C("Solution 5: merging configuration", r"""
const defaults = { port: 8080, debug: false, database: { host: "localhost", port: 5432, pool: 5 } };

function loadFile(text) {
  try {
    return JSON.parse(text);
  } catch {
    console.log("warning: invalid settings file, using defaults");
    return {};
  }
}
function merge(base, extra) {
  return {
    ...base,
    ...extra,
    database: { ...base.database, ...(extra.database ?? {}) },
  };
}
const fileText = '{"debug": true, "database": {"host": "db.internal", "pool": 20}}';
const cliOverrides = { port: 9000 };
const config = merge(merge(defaults, loadFile(fileText)), cliOverrides);
console.log(JSON.stringify(config, null, 2));
const fallback = merge(defaults, loadFile("{not json"));
console.log(fallback.database.host);
""", r"""
{
  "port": 9000,
  "debug": true,
  "database": {
    "host": "db.internal",
    "port": 5432,
    "pool": 20
  }
}
warning: invalid settings file, using defaults
localhost
""", r"""
- `catch {` without a parameter is allowed when the error object is not needed.
- `merge` spreads the top level and then merges `database` separately so that the default `port: 5432` survives.
- Merging twice applies file settings, then command-line settings, which have the highest priority.
"""),
])

QUIZ = L("Quiz: Objects and JSON", 20, r"""
## Learning objectives

- check your understanding of objects and JSON.
""", quiz=[
    Q("output", "What does this print?", "`undefined 1`", "`o.key` looks for a property named \"key\"; `o[key]` uses the variable.", code=r"""
const o = { a: 1 };
const key = "a";
console.log(o.key, o[key]);
"""),
    Q("mcq", "Which is valid JSON?", 2, "JSON needs double-quoted keys and strings and no trailing commas.",
      options=["{name: \"Ana\"}", "{'name': 'Ana'}", "{\"name\": \"Ana\"}", "{\"name\": \"Ana\",}"]),
    Q("output", "What does this print?", "`{\"a\":1}`", "Properties with `undefined` values are omitted.",
      code='console.log(JSON.stringify({ a: 1, b: undefined }));'),
    Q("truefalse", "`{ ...obj }` creates a deep copy of `obj`.", False, "Spread copies one level; nested objects are shared."),
    Q("multi", "Which expressions safely return `undefined` when `user` is `{}`?", [0, 2],
      "Optional chaining stops at `undefined`; `user.address.city` throws.",
      options=["user.address?.city", "user.address.city", "user?.address?.city", "user.address.city?.()"]),
    Q("fill", "To turn `[[\"a\", 1], [\"b\", 2]]` into `{ a: 1, b: 2 }`, call `Object.______(pairs)`.", "`fromEntries`",
      "`Object.entries` is the reverse."),
    Q("debug", "This should print `Ravi` but prints `undefined`. Why?",
      "Arrow functions do not have their own `this`; use method syntax `name() { return this.first; }`.",
      "In an arrow defined at the top level, `this` is not the object.", code=r"""
const p = { first: "Ravi", name: () => this.first };
console.log(p.name());
"""),
    Q("short", "What happens when `JSON.parse` receives invalid text, and how should your code handle it?",
      "It throws a SyntaxError; wrap the call in try...catch and fall back or report the error.",
      "External input can always be malformed."),
    Q("output", "What does this print?", "`[ '1', 'b', 'a' ]`", "Integer-like keys come first, then string keys in insertion order.",
      code='console.log(Object.keys({ b: 1, a: 2, 1: 3 }));'),
    Q("mcq", "Which method returns `[key, value]` pairs for every own enumerable string property of an object?", 1,
      "`Object.entries(obj)` yields `[key, value]` arrays that pair naturally with `for...of` destructuring or `.map()`.",
      options=["Object.keys(obj)", "Object.entries(obj)", "Object.values(obj)", "Object.assign(obj)"]),
])

ASSIGN = L("Assignment: Library Catalogue", 55, r"""
## Learning objectives

- model structured domain records using arrays of objects and fast ID lookup maps,
- parse external JSON defensively inside `try...catch` without crashing on malformed input,
- perform immutable updates using object/array spread syntax and export pretty-printed JSON.

## Design notes and edge cases

Build `byId` once with `Object.fromEntries` rather than repeatedly scanning the array with `.find()`. When updating book id `2` as borrowed, return a fresh array with `.map` and a shallow-copied object `{ ...b, available: false }` so the original `books` array and `byId[2]` remain unchanged.
""", assignment={
    "title": "Library catalogue",
    "brief": "Build a small in-memory library catalogue that loads books from JSON text, answers queries and exports a summary as JSON.",
    "requirements": [
        "Parse the provided JSON text of books (`id`, `title`, `author`, `year`, `genres`, `available`). Report invalid JSON without crashing.",
        "Build a lookup object by `id` and print the title of book id 3.",
        "Print all available books sorted by year, as `year - title (author)`.",
        "Count books per genre (a book can have several genres) and print the counts sorted by genre name.",
        "Mark book id 2 as borrowed without mutating the parsed data (create an updated copy) and show that the original is unchanged.",
        "Export `{ total, available, genres }` as pretty-printed JSON.",
    ],
    "rubric": [("Safe JSON parsing", 15), ("Correct lookup and queries", 25), ("Correct genre counts", 20),
               ("Immutable update demonstrated", 20), ("Correct JSON export and readability", 20)],
    "hints": ["`books.map((b) => (b.id === 2 ? { ...b, available: false } : b))` produces an updated copy."],
    "solution": C("Library catalogue reference solution", r"""
const text = `[
  {"id": 1, "title": "Clean Code", "author": "Robert Martin", "year": 2008, "genres": ["software"], "available": true},
  {"id": 2, "title": "Dune", "author": "Frank Herbert", "year": 1965, "genres": ["sci-fi", "classic"], "available": true},
  {"id": 3, "title": "Emma", "author": "Jane Austen", "year": 1815, "genres": ["classic", "romance"], "available": false},
  {"id": 4, "title": "Neuromancer", "author": "William Gibson", "year": 1984, "genres": ["sci-fi"], "available": true}
]`;

function parseBooks(json) {
  try {
    return JSON.parse(json);
  } catch (err) {
    console.log("Could not read catalogue:", err.message);
    return [];
  }
}

const books = parseBooks(text);
const byId = Object.fromEntries(books.map((b) => [b.id, b]));
console.log("Book 3:", byId[3].title);

console.log("Available:");
books
  .filter((b) => b.available)
  .toSorted((a, b) => a.year - b.year)
  .forEach((b) => console.log(`  ${b.year} - ${b.title} (${b.author})`));

const genres = {};
for (const genre of books.flatMap((b) => b.genres)) {
  genres[genre] = (genres[genre] ?? 0) + 1;
}
const sortedGenres = Object.fromEntries(Object.entries(genres).sort((a, b) => a[0].localeCompare(b[0])));
console.log("Genres:", sortedGenres);

const updated = books.map((b) => (b.id === 2 ? { ...b, available: false } : b));
console.log("Dune available (original/updated):", byId[2].available, updated.find((b) => b.id === 2).available);

const summary = {
  total: updated.length,
  available: updated.filter((b) => b.available).length,
  genres: sortedGenres,
};
console.log(JSON.stringify(summary, null, 2));
parseBooks("[{bad json}]");
""", r"""
Book 3: Emma
Available:
  1965 - Dune (Frank Herbert)
  1984 - Neuromancer (William Gibson)
  2008 - Clean Code (Robert Martin)
Genres: { classic: 2, romance: 1, 'sci-fi': 2, software: 1 }
Dune available (original/updated): true false
{
  "total": 4,
  "available": 2,
  "genres": {
    "classic": 2,
    "romance": 1,
    "sci-fi": 2,
    "software": 1
  }
}
Could not read catalogue: Expected property name or '}' in JSON at position 2 (line 1 column 3)
""", r"""
- `flatMap` collects every genre of every book into one list before counting.
- The update creates a new array and a new object only for the changed book; `byId[2]` still points at the original.
- The last line shows the SyntaxError message from Node.js 22 for invalid JSON.
"""),
})

MODULE = M("Objects and JSON", "Object literals, properties and methods, iteration, copying and merging, nested data, optional chaining and JSON.", [
    S("Concepts", "Objects, nested data and JSON.", [L1, L2, L3]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
