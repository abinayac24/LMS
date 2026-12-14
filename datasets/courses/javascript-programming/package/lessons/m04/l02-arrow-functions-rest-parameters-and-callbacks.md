## Learning objectives

By the end of this lesson you will be able to:

- write arrow functions in their short and long forms,
- collect any number of arguments with rest parameters,
- pass functions as arguments (callbacks) and return functions from functions,
- explain when not to use an arrow function.

## Arrow functions

Arrow functions are a compact syntax for function expressions:

```js
const double = (x) => x * 2;              // expression body: the value is returned
const add = (a, b) => a + b;
const hello = () => "hi";                 // no parameters: empty parentheses
const toPoint = (x, y) => ({ x, y });     // returning an object literal: wrap it in ( )
const describe = (n) => {                 // block body: needs an explicit return
  const kind = n % 2 === 0 ? "even" : "odd";
  return `${n} is ${kind}`;
};
```

| Feature | function | arrow |
|---|---|---|
| Own `this` | yes (depends on the call) | no, uses the surrounding `this` |
| `arguments` object | yes | no |
| Can be used with `new` | yes | no |
| Hoisted (declaration form) | yes | no (it is an expression) |

The missing `this` is a feature: arrows are ideal for callbacks inside methods (module 9). For the same reason do
not use arrows as object methods that need `this`.

## Rest parameters

`...name` as the **last** parameter collects all remaining arguments into a real array:

```js
function sum(...numbers) {
  let total = 0;
  for (const n of numbers) total += n;
  return total;
}
sum(1, 2, 3); // 6
```

Older code uses the `arguments` object instead; it is array-like but not an array, and arrows do not have it. Prefer
rest parameters.

## Functions are values

Because functions are values you can:

- store them in variables, arrays and objects,
- pass them to other functions (**callbacks**),
- return them from functions.

A function that takes or returns another function is a **higher-order function**. You already met one:
`array.map(fn)` calls `fn` on each element. Module 5 uses `map`, `filter`, `reduce` and `sort`, all of which take
callbacks, and module 12 uses callbacks for asynchronous work.

## Returning functions

A function can build and return a specialised function:

```js
function multiplier(factor) {
  return (x) => x * factor;
}
const triple = multiplier(3);
triple(5); // 15
```

The returned function still remembers `factor` after `multiplier` has finished. That is a **closure**, the subject
of module 9.

## Common mistakes

- **Returning an object literal from a short arrow without parentheses**: `() => { a: 1 }` is a block with a label
  and returns `undefined`. Write `() => ({ a: 1 })`.
- **Forgetting `return` in a block-bodied arrow**.
- **Calling the callback instead of passing it**: `setTimeout(run(), 100)` calls `run` immediately. Pass `run`.
- **Putting a rest parameter anywhere but last**: `SyntaxError`.

#### Example: Arrow function forms

```js
const double = (x) => x * 2;
const add = (a, b) => a + b;
const hello = () => "hi";
const toPoint = (x, y) => ({ x, y });
const broken = () => { value: 1 };
const describe = (n) => {
  const kind = n % 2 === 0 ? "even" : "odd";
  return `${n} is ${kind}`;
};
console.log(double(21), add(2, 3), hello());
console.log(toPoint(1, 2));
console.log(broken());
console.log(describe(7));
```

Expected output:

```text
42 5 hi
{ x: 1, y: 2 }
undefined
7 is odd
```

- `{ x, y }` is shorthand for `{ x: x, y: y }`; the parentheses make it an expression.
- In `broken`, the braces are a function body and `value:` is a label, so nothing is returned.

#### Example: Rest parameters and higher-order functions

```js
function sum(...numbers) {
  let total = 0;
  for (const n of numbers) {
    total += n;
  }
  return total;
}
function describeCall(first, ...others) {
  return `first=${first}, others=${others.length}`;
}
console.log(sum(), sum(5), sum(1, 2, 3, 4));
console.log(describeCall("a", "b", "c"));

function applyTwice(fn, value) {
  return fn(fn(value));
}
console.log(applyTwice((x) => x + 10, 1));
console.log(applyTwice((s) => s + "!", "hey"));

function multiplier(factor) {
  return (x) => x * factor;
}
const triple = multiplier(3);
const half = multiplier(0.5);
console.log(triple(5), half(9));

const operations = { add: (a, b) => a + b, sub: (a, b) => a - b };
for (const name of ["add", "sub"]) {
  console.log(name, operations[name](10, 4));
}
```

Expected output:

```text
0 5 10
first=a, others=2
21
hey!!
15 4.5
add 14
sub 6
```

- With no arguments, `numbers` is an empty array and the sum is 0.
- `applyTwice` receives a function and calls it twice.
- `multiplier` returns a new function each time; `triple` and `half` remember different factors.
- Functions stored in an object are looked up by name and called.
