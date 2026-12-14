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

#### Example: stringify: compact, pretty and filtered

```js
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
```

Expected output:

```text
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
```

- `note` (undefined) and `format` (function) are left out; `NaN` becomes `null`; the date becomes an ISO string.
  `Date.UTC` makes the date independent of the computer's time zone.
- `null, 2` pretty-prints with two-space indentation.
- An array replacer keeps only the listed keys.
- A function replacer can transform values; `slice(0, 27)` just shortens the printed line.
- In arrays, unsupported values become `null`; a `Map` must be converted to an object first.

#### Example: parse: reviver and safe parsing

```js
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
```

Expected output:

```text
string 9
true 2026
{ ok: true, value: { a: 1 } }
{ ok: false, error: 'SyntaxError' }
{ ok: false, error: 'SyntaxError' }
{ ok: true, value: null }
```

- Without a reviver the date stays a string.
- The reviver turns the `joined` value into a `Date`.
- Single quotes and trailing commas are invalid JSON and throw `SyntaxError`; `"null"` is valid JSON.
- Returning `{ ok, value }` / `{ ok, error }` is a simple pattern for code that must not crash on bad input.
