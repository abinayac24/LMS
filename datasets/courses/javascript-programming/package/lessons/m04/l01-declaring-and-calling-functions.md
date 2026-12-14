## Learning objectives

By the end of this lesson you will be able to:

- declare functions with declarations and expressions,
- pass arguments and return values,
- use default parameters and explain what happens with missing or extra arguments,
- write small, single-purpose functions with clear names.

## Why functions

A **function** is a named, reusable block of code. Functions let you give a name to an idea ("calculate tax"),
write it once, test it once, and use it many times. Programs built from small functions are easier to read, test
and change.

## Function declarations

```js
function add(a, b) {
  return a + b;
}
const result = add(2, 3); // 5
```

- `a` and `b` are **parameters**: names for the values the function receives.
- `2` and `3` are **arguments**: the actual values passed in a call.
- `return` ends the function and gives back a value. A function without `return` (or with a bare `return;`)
  returns `undefined`.

Function declarations are **hoisted**: you can call them before the line where they are written, because the whole
declaration is set up when the scope starts.

## Function expressions

A function is a value, so it can be stored in a variable:

```js
const multiply = function (a, b) {
  return a * b;
};
```

Function expressions are not hoisted like declarations: `multiply` is in the temporal dead zone until its line runs.

## Parameters and arguments

JavaScript does not check the number of arguments:

- **missing** arguments are `undefined`,
- **extra** arguments are ignored (they are still available through rest parameters, next lesson).

**Default parameters** give a value when the argument is missing or `undefined`:

```js
function greet(name = "guest", greeting = "Hello") {
  return `${greeting}, ${name}!`;
}
```

Passing `null` does not trigger the default; only `undefined` does.

## Pass by value, objects by reference value

Primitives are copied into parameters, so a function cannot change the caller's variable. Objects and arrays are
passed as a reference to the same object, so a function **can change their contents** (but not rebind the caller's
variable). Prefer functions that return new values instead of modifying their inputs; module 5 shows how.

## Good function design

- One job per function; if you need "and" to describe it, consider splitting it.
- Verb names for actions (`calculateTotal`, `formatDate`), `is`/`has` names for booleans (`isValidEmail`).
- Few parameters (up to three); for more, pass an options object (module 8).
- Return results instead of printing inside the function, so callers decide what to do with them.

## Common mistakes

- **Forgetting `return`** and getting `undefined`.
- **Printing instead of returning** (`console.log(x)` inside, then `undefined` outside).
- **Calling without parentheses**: `add` is the function itself; `add(1, 2)` calls it.
- **Code after `return`** never runs.

#### Example: Declarations, expressions, defaults and missing arguments

```js
console.log(square(4));

function square(x) {
  return x * x;
}

const cube = function (x) {
  return x * x * x;
};

function greet(name = "guest", greeting = "Hello") {
  return `${greeting}, ${name}!`;
}

function noReturn() {
  const unused = 1;
}

console.log(cube(3));
console.log(greet("Lena"));
console.log(greet());
console.log(greet(undefined, "Hi"));
console.log(greet(null));
console.log(noReturn());
console.log(square(2, 99, 100));
console.log(typeof square);
```

Expected output:

```text
16
27
Hello, Lena!
Hello, guest!
Hi, guest!
Hello, null!
undefined
4
function
```

- `square` is called before its declaration; declarations are hoisted.
- `greet()` uses both defaults; `greet(undefined, "Hi")` uses only the first default.
- `null` is a real value, so the default is not applied.
- Extra arguments to `square` are ignored.

#### Example: Primitives are copied, objects are shared

```js
function addOne(n) {
  n = n + 1;
  return n;
}
let count = 5;
const newCount = addOne(count);
console.log(count, newCount);

function addTag(list, tag) {
  list.push(tag);
}
const tags = ["js"];
addTag(tags, "node");
console.log(tags);

function withTag(list, tag) {
  return [...list, tag];
}
const more = withTag(tags, "web");
console.log(tags, more);
```

Expected output:

```text
5 6
[ 'js', 'node' ]
[ 'js', 'node' ] [ 'js', 'node', 'web' ]
```

- `addOne` changes its own copy `n`; `count` stays 5.
- `addTag` mutates the caller's array through the shared reference.
- `withTag` builds a new array with the spread syntax `[...list, tag]` (module 8) and leaves the input unchanged,
  which is usually the safer design.
