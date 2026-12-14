## Learning objectives

By the end of this lesson you will be able to:

- declare variables with `let` and `const` and choose between them,
- explain block scope and the temporal dead zone,
- recognise `var` in older code and explain how it differs,
- follow JavaScript naming rules and conventions.

## What a variable is

A **variable** is a name bound to a value. You declare it once and then use the name wherever you need the value.

```js
let score = 10;      // declare and initialise
score = score + 5;   // reassign
const PI = 3.14159;  // a binding that cannot be reassigned
```

## `let`: a binding you may reassign

Use `let` when the value will change: counters, running totals, the current state of something. A `let` variable
declared without a value holds `undefined` until you assign one.

## `const`: a binding you may not reassign

Use `const` for everything else, which in practice is most variables. Reassigning a `const` throws
`TypeError: Assignment to constant variable.` A `const` must be initialised in its declaration.

`const` protects the **binding**, not the value. If the value is an object or array, its contents can still change:

```js
const list = [1, 2];
list.push(3);     // allowed: the array changes, the binding does not
list = [];        // TypeError: Assignment to constant variable.
```

A good rule: **start with `const`; change to `let` only when you actually need to reassign.** Readers then know
at a glance which names change.

## Block scope

`let` and `const` are **block-scoped**: they exist only inside the nearest `{ ... }` block (an `if`, a loop, a
function body or a bare block). An inner block can declare a variable with the same name; it **shadows** the outer
one inside the block.

## The temporal dead zone (TDZ)

A `let`/`const` variable exists from the start of its block, but you may not touch it before the declaration line
runs. Accessing it early throws `ReferenceError: Cannot access 'x' before initialization`. The region between the
start of the block and the declaration is called the temporal dead zone. It exists to catch "used before defined"
bugs.

## `var`: the old way

Before 2015, `var` was the only keyword. You will see it in older code and tutorials. Differences:

| | `var` | `let` | `const` |
|---|---|---|---|
| Scope | function | block | block |
| Use before declaration | gives `undefined` (hoisted) | ReferenceError (TDZ) | ReferenceError (TDZ) |
| Redeclare in same scope | allowed | SyntaxError | SyntaxError |
| Reassign | yes | yes | no |

Because `var` ignores blocks, a `var` declared inside an `if` or a loop is visible in the whole function, which leads
to bugs. Do not use `var` in new code.

## Naming rules and conventions

- Names may contain letters, digits, `_` and `$`, and must not start with a digit.
- Reserved words (`let`, `class`, `return`, `if`, ...) cannot be names.
- Names are case-sensitive: `total` and `Total` are different.
- Conventions: `camelCase` for variables and functions (`totalPrice`), `PascalCase` for classes (`ShoppingCart`),
  `UPPER_SNAKE_CASE` for fixed configuration constants (`MAX_RETRIES`).
- Choose descriptive names: `remainingSeats` beats `rs` or `x2`.

## Common mistakes

- **Declaring a variable twice with `let`** in the same block: `SyntaxError: Identifier 'x' has already been declared`.
- **Assigning without declaring** (`total = 5;`). In non-strict scripts this silently creates a global; in strict
  mode and in modules it throws `ReferenceError`. Always declare.
- **Thinking `const` makes an object read-only.** Use `Object.freeze` for that (module 6).
- **Using `var` in loops with callbacks**, which shares one variable across all iterations (module 9 shows why).

#### Example: let, const and reassignment

```js
let visitors = 0;
visitors = visitors + 1;
visitors += 2;
console.log("visitors:", visitors);

const siteName = "Book Corner";
console.log("site:", siteName);

const shelf = ["novel"];
shelf.push("atlas");
console.log("shelf:", shelf);

let notSetYet;
console.log("notSetYet:", notSetYet);

try {
  siteName = "Other";
} catch (err) {
  console.log(err.name + ": " + err.message);
}
```

Expected output:

```text
visitors: 3
site: Book Corner
shelf: [ 'novel', 'atlas' ]
notSetYet: undefined
TypeError: Assignment to constant variable.
```

- `visitors += 2` is short for `visitors = visitors + 2`.
- `shelf.push` changes the array the constant points to; that is allowed.
- `console.log` shows arrays with spaces inside the brackets and strings in single quotes; this is Node.js's display
  format, not JavaScript syntax you must type.
- `try { ... } catch (err)` (module 11) catches the error so the program can print it and continue.

#### Example: Block scope, shadowing and the temporal dead zone

```js
const level = "outer";
{
  const level = "inner";
  console.log("inside block:", level);
}
console.log("outside block:", level);

if (true) {
  var leaky = "var ignores blocks";
  let tidy = "let stays in the block";
}
console.log(leaky);
console.log(typeof tidy);

try {
  console.log(early);
  let early = 1;
} catch (err) {
  console.log(err.name + ": " + err.message);
}
```

Expected output:

```text
inside block: inner
outside block: outer
var ignores blocks
undefined
ReferenceError: Cannot access 'early' before initialization
```

- The inner `level` shadows the outer one only inside `{ }`.
- `leaky` was declared with `var`, so it is visible after the `if` block. `tidy` is not: `typeof` of an undeclared
  name returns `"undefined"` instead of throwing, which makes it handy for this demonstration.
- `early` is in its temporal dead zone when it is read, so a `ReferenceError` is thrown.
