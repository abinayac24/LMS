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

#### Example: Creating, reading and changing an object

```js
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
```

Expected output:

```text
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
```

- Missing properties read as `undefined`.
- Node.js prints larger objects on several lines; keys that are not identifiers are shown quoted.
- `book.field` looks for a property literally called "field".
- `toString` is inherited from `Object.prototype`, so `in` finds it but `Object.hasOwn` does not.

#### Example: Methods, iteration and transformation

```js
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
```

Expected output:

```text
Ravi has 150
tea: 2.00
coffee: 3.00
cake: 4.50
[ 'tea', 'coffee', 'cake' ] [ 2, 3, 4.5 ]
{ tea: 2.2, coffee: 3.3, cake: 4.95 }
[ '2', '10', 'z', 'a' ]
1
```

- `this` inside `deposit` and `describe` is `account` because they are called as `account.method()`.
- `Object.entries` + destructuring is the idiomatic loop over an object.
- `fromEntries` turns the transformed pairs back into an object.
- Integer-like keys are listed first in numeric order, then string keys in insertion order.
- Writing to a frozen object is silently ignored in this (non-strict) script.
