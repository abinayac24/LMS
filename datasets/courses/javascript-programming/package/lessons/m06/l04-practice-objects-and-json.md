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

#### Example: Solution 1: contact card

```js
const contact = { name: "Mei", phone: "555-0101", emails: ["mei@example.com"] };
contact.company = "Northwind";
delete contact.phone;
for (const [key, value] of Object.entries(contact)) {
  console.log(`${key}: ${Array.isArray(value) ? value.join(", ") : value}`);
}
```

Expected output:

```text
name: Mei
emails: mei@example.com
company: Northwind
```

- Deleting `phone` removes it from the iteration; `company` was added last, so it is listed last.

#### Example: Solution 2: invert a dictionary

```js
const greetings = { en: "hello", fr: "bonjour", es: "hola" };
const inverted = Object.fromEntries(Object.entries(greetings).map(([lang, word]) => [word, lang]));
console.log(inverted);
```

Expected output:

```text
{ hello: 'en', bonjour: 'fr', hola: 'es' }
```

- Swapping each pair and rebuilding the object is a one-line transformation.

#### Example: Solution 3: groupBy

```js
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
```

Expected output:

```text
{
  a: [ 'apple', 'avocado' ],
  b: [ 'banana', 'blueberry' ],
  c: [ 'cherry' ]
}
{ odd: [ 1, 3, 5 ], even: [ 2, 4, 6 ] }
```

- `groups[key] ??= []` creates the array the first time a key is seen and returns it, so `.push` works in one line.

#### Example: Solution 4: fixed settings

```js
const settings = JSON.parse('{"theme": "dark"}');
const key = "theme";
console.log(settings[key]);
```

Expected output:

```text
dark
```

- Valid JSON uses double quotes around keys and strings.

#### Example: Solution 5: merging configuration

```js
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
```

Expected output:

```text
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
```

- `catch {` without a parameter is allowed when the error object is not needed.
- `merge` spreads the top level and then merges `database` separately so that the default `port: 5432` survives.
- Merging twice applies file settings, then command-line settings, which have the highest priority.
