## Learning objectives

By the end of this lesson you will be able to:

- explain global, function and block scope and the scope chain,
- predict which variable a name refers to,
- explain hoisting of declarations, `var`, `let`/`const` and function expressions,
- write pure functions and recognise side effects.

## Scope

**Scope** is the region of code where a name is visible.

- **Global scope**: names declared at the top level of a script. In Node.js, each CommonJS file has its own module
  scope, so top-level names are not shared between files unless exported.
- **Function scope**: parameters and variables declared inside a function.
- **Block scope**: `let`/`const` inside `{ }`.

## The scope chain (lexical scope)

When code uses a name, JavaScript looks in the current scope, then the enclosing scope, and so on up to the global
scope. If the name is not found anywhere, a `ReferenceError` is thrown. The chain is determined by **where the code is
written** (lexical scope), not by where a function is called from. Inner functions can read and change variables of
outer functions; outer code cannot see inner variables.

## Hoisting summary

Before running a scope, JavaScript registers all declarations in it:

| Declaration | Before its line runs |
|---|---|
| `function f() {}` | fully usable |
| `var x = 1` | exists, value `undefined` |
| `let`/`const` | exists but in the temporal dead zone (ReferenceError) |
| `const f = () => {}` | same as `const`: not callable yet |
| `class C {}` | temporal dead zone |

Write declarations before use anyway; it reads naturally and avoids surprises.

## Pure functions and side effects

A **pure function** returns a value computed only from its arguments and changes nothing outside itself. Calling it
twice with the same arguments always gives the same result. Pure functions are easy to test and reason about.

A **side effect** is anything else a function does: changing a global variable, mutating an argument, printing,
writing a file, sending a request. Programs need side effects, but keep them in a few clearly named places and keep
the logic pure.

## Recursion

A function may call itself. A recursive function needs a **base case** that stops the recursion, and every
recursive call must move towards it. Without a base case you get `RangeError: Maximum call stack size exceeded`.
Recursion is natural for nested structures (folders, trees, nested comments); for simple counting, a loop is usually
clearer.

## Common mistakes

- **Shadowing by accident**: declaring `let total` inside a function when you meant to update the outer `total`.
- **Relying on global variables** from inside functions, making them impure and hard to test.
- **Recursion without a reachable base case.**

#### Example: Scope chain and shadowing

```js
const appName = "Tracker";
let counter = 0;

function outer() {
  const outerValue = "outer";
  function inner() {
    const innerValue = "inner";
    counter++;
    return `${appName} / ${outerValue} / ${innerValue} / counter=${counter}`;
  }
  return inner();
}

console.log(outer());
console.log(outer());

function shadow() {
  const appName = "Local";
  return appName;
}
console.log(shadow(), appName);

try {
  console.log(outerValue);
} catch (err) {
  console.log(err.name + ": " + err.message);
}
```

Expected output:

```text
Tracker / outer / inner / counter=1
Tracker / outer / inner / counter=2
Local Tracker
ReferenceError: outerValue is not defined
```

- `inner` reads `appName` (global), `outerValue` (from `outer`) and its own `innerValue`, and changes `counter`.
- `shadow` declares its own `appName`, hiding the global one only inside the function.
- `outerValue` does not exist at the top level.

#### Example: Pure versus impure and a recursive function

```js
let taxRate = 0.2;

function priceWithTaxImpure(price) {
  return price * (1 + taxRate);
}
function priceWithTax(price, rate) {
  return price * (1 + rate);
}
console.log(priceWithTaxImpure(100), priceWithTax(100, 0.2));
taxRate = 0.25;
console.log(priceWithTaxImpure(100), priceWithTax(100, 0.2));

function factorial(n) {
  if (n <= 1) {
    return 1;
  }
  return n * factorial(n - 1);
}
console.log(factorial(5), factorial(10));

function countDown(n) {
  if (n < 0) {
    return [];
  }
  return [n, ...countDown(n - 1)];
}
console.log(countDown(4).join(" "));
```

Expected output:

```text
120 120
125 120
120 3628800
4 3 2 1 0
```

- The impure version silently changes its result when the global `taxRate` changes; the pure one depends only on its
  arguments.
- `factorial(5)` = 5 * 4 * 3 * 2 * 1 = 120; the base case `n <= 1` stops the recursion.
- `countDown` builds an array recursively; the base case returns an empty array.
