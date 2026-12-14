from h import C, L, Q, S, M, links

L1 = L("Declaring and Calling Functions", 40, r"""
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
""", code=[
    C("Declarations, expressions, defaults and missing arguments", r"""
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
""", r"""
16
27
Hello, Lena!
Hello, guest!
Hi, guest!
Hello, null!
undefined
4
function
""", r"""
- `square` is called before its declaration; declarations are hoisted.
- `greet()` uses both defaults; `greet(undefined, "Hi")` uses only the first default.
- `null` is a real value, so the default is not applied.
- Extra arguments to `square` are ignored.
"""),
    C("Primitives are copied, objects are shared", r"""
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
""", r"""
5 6
[ 'js', 'node' ]
[ 'js', 'node' ] [ 'js', 'node', 'web' ]
""", r"""
- `addOne` changes its own copy `n`; `count` stays 5.
- `addTag` mutates the caller's array through the shared reference.
- `withTag` builds a new array with the spread syntax `[...list, tag]` (module 8) and leaves the input unchanged,
  which is usually the safer design.
"""),
], links=links("functions"))

L2 = L("Arrow Functions, Rest Parameters and Callbacks", 40, r"""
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
""", code=[
    C("Arrow function forms", r"""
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
""", r"""
42 5 hi
{ x: 1, y: 2 }
undefined
7 is odd
""", r"""
- `{ x, y }` is shorthand for `{ x: x, y: y }`; the parentheses make it an expression.
- In `broken`, the braces are a function body and `value:` is a label, so nothing is returned.
"""),
    C("Rest parameters and higher-order functions", r"""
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
""", r"""
0 5 10
first=a, others=2
21
hey!!
15 4.5
add 14
sub 6
""", r"""
- With no arguments, `numbers` is an empty array and the sum is 0.
- `applyTwice` receives a function and calls it twice.
- `multiplier` returns a new function each time; `triple` and `half` remember different factors.
- Functions stored in an object are looked up by name and called.
"""),
], links=links("arrow", "rest", "functions"))

L3 = L("Scope, Hoisting and Pure Functions", 35, r"""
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
""", code=[
    C("Scope chain and shadowing", r"""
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
""", r"""
Tracker / outer / inner / counter=1
Tracker / outer / inner / counter=2
Local Tracker
ReferenceError: outerValue is not defined
""", r"""
- `inner` reads `appName` (global), `outerValue` (from `outer`) and its own `innerValue`, and changes `counter`.
- `shadow` declares its own `appName`, hiding the global one only inside the function.
- `outerValue` does not exist at the top level.
"""),
    C("Pure versus impure and a recursive function", r"""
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
""", r"""
120 120
125 120
120 3628800
4 3 2 1 0
""", r"""
- The impure version silently changes its result when the global `taxRate` changes; the pure one depends only on its
  arguments.
- `factorial(5)` = 5 * 4 * 3 * 2 * 1 = 120; the base case `n <= 1` stops the recursion.
- `countDown` builds an array recursively; the base case returns an empty array.
"""),
], links=links("scope", "functions"))

PRACTICE = L("Practice: Functions", 50, r"""
## Learning objectives

- practise writing small functions with parameters, defaults and returns,
- use callbacks and closures in simple situations,
- find bugs in function code.

## Exercise 1 (beginner): BMI helper

Write `bmi(weightKg, heightM)` returning the BMI rounded to one decimal (as a number) and `bmiCategory(value)`
returning `"underweight"` (< 18.5), `"normal"` (< 25), `"overweight"` (< 30) or `"obese"`. Print both for three people.

## Exercise 2 (intermediate): Statistics with rest parameters

Write `stats(...values)` returning an object `{ count, min, max, mean }`. For no values return
`{ count: 0, min: null, max: null, mean: null }`.

## Exercise 3 (intermediate): A function factory

Write `makeFormatter(currency, decimals = 2)` that returns a function formatting a number as e.g. `EUR 12.50`.

## Exercise 4 (debugging)

```js
const area = (w, h) => { w * h };
function label(shape, w, h) {
  console.log(`${shape}: ${area(w, h)}`);
}
const text = label("rect", 3, 4);
console.log(text.toUpperCase());
```

Expected `RECT: 12`. Bugs: (1) the block-bodied arrow does not return, so `area` gives `undefined`; use `(w, h) => w * h`.
(2) `label` prints instead of returning, so `text` is `undefined` and `toUpperCase` throws
`TypeError: Cannot read properties of undefined`. Return the string.

## Exercise 5 (advanced): Real-world scenario, a discount engine

A shop applies rules in order: members get 10% off, orders over 100 get another 5 off (a fixed amount, applied after
the percentage), and a coupon `"WELCOME"` gives 15% off the original price instead of the member discount if that is
better. Write `finalPrice(total, { member = false, coupon = "" } = {})` and test it on four orders.
""", code=[
    C("Solution 1: BMI helper", r"""
function bmi(weightKg, heightM) {
  return Math.round((weightKg / (heightM * heightM)) * 10) / 10;
}
function bmiCategory(value) {
  if (value < 18.5) return "underweight";
  if (value < 25) return "normal";
  if (value < 30) return "overweight";
  return "obese";
}
for (const [name, w, h] of [["Ana", 52, 1.7], ["Ben", 80, 1.8], ["Cy", 95, 1.75]]) {
  const value = bmi(w, h);
  console.log(`${name}: ${value} (${bmiCategory(value)})`);
}
""", r"""
Ana: 18 (underweight)
Ben: 24.7 (normal)
Cy: 31 (obese)
""", r"""
- Multiplying by 10, rounding and dividing by 10 rounds to one decimal and keeps a number (unlike `toFixed`).
- 52 / 2.89 = 17.99 -> 18; 80 / 3.24 = 24.69 -> 24.7; 95 / 3.0625 = 31.02 -> 31.
"""),
    C("Solution 2: statistics with rest parameters", r"""
function stats(...values) {
  if (values.length === 0) {
    return { count: 0, min: null, max: null, mean: null };
  }
  let min = values[0];
  let max = values[0];
  let total = 0;
  for (const v of values) {
    if (v < min) min = v;
    if (v > max) max = v;
    total += v;
  }
  return { count: values.length, min, max, mean: total / values.length };
}
console.log(stats(4, 8, 15, 16, 23, 42));
console.log(stats());
""", r"""
{ count: 6, min: 4, max: 42, mean: 18 }
{ count: 0, min: null, max: null, mean: null }
""", r"""
- `{ count: ..., min, max, ... }` uses shorthand properties for variables with the same name.
- Starting `min`/`max` at the first value avoids assuming any range.
"""),
    C("Solution 3: formatter factory", r"""
function makeFormatter(currency, decimals = 2) {
  return (amount) => `${currency} ${amount.toFixed(decimals)}`;
}
const eur = makeFormatter("EUR");
const jpy = makeFormatter("JPY", 0);
console.log(eur(12.5), eur(3));
console.log(jpy(1500.4));
""", r"""
EUR 12.50 EUR 3.00
JPY 1500
""", r"""
- Each returned arrow remembers its own `currency` and `decimals` (a closure).
"""),
    C("Solution 4: fixed area label", r"""
const area = (w, h) => w * h;
function label(shape, w, h) {
  return `${shape}: ${area(w, h)}`;
}
const text = label("rect", 3, 4);
console.log(text.toUpperCase());
""", r"""
RECT: 12
""", r"""
- The concise arrow returns its expression; `label` now returns the string so the caller can transform it.
"""),
    C("Solution 5: discount engine", r"""
function finalPrice(total, { member = false, coupon = "" } = {}) {
  const memberPrice = member ? total * 0.9 : total;
  const couponPrice = coupon === "WELCOME" ? total * 0.85 : total;
  let price = Math.min(memberPrice, couponPrice);
  if (total > 100) {
    price -= 5;
  }
  return Math.round(price * 100) / 100;
}
console.log(finalPrice(80));
console.log(finalPrice(80, { member: true }));
console.log(finalPrice(200, { member: true, coupon: "WELCOME" }));
console.log(finalPrice(120, { coupon: "SPRING" }));
""", r"""
80
72
165
115
""", r"""
- The second parameter is an options object with defaults, destructured in the parameter list (module 8 explains the
  syntax); `= {}` lets callers omit it entirely.
- For 200 with both: member 180, coupon 170, the better is 170, minus 5 = 165.
- An unknown coupon changes nothing: 120 - 5 = 115.
"""),
])

QUIZ = L("Quiz: Functions and Scope", 20, r"""
## Learning objectives

- check your understanding of functions, arrow functions and scope.
""", quiz=[
    Q("output", "What does this print?", "`undefined`", "A function without `return` returns `undefined`.", code=r"""
function f(x) { x * 2; }
console.log(f(3));
"""),
    Q("mcq", "Which call uses the default value of `b` in `function f(a, b = 5)`?", 2,
      "Defaults apply only when the argument is missing or `undefined`.",
      options=["f(1, null)", "f(1, 0)", "f(1, undefined)", "f(1, \"\")"]),
    Q("output", "What does this print?", "`{ id: 7 }`", "Parentheses make the object literal the returned expression.", code=r"""
const make = (id) => ({ id });
console.log(make(7));
"""),
    Q("truefalse", "Function declarations can be called before the line where they appear in the same scope.", True,
      "Function declarations are hoisted completely."),
    Q("multi", "Which statements about arrow functions are true?", [0, 1, 3],
      "Arrows have no own `this`, no `arguments`, cannot be used with `new`, and are expressions (not hoisted like declarations).",
      options=["They do not have their own `this`", "They cannot be called with `new`", "They are hoisted like function declarations", "A concise body returns its expression"]),
    Q("fill", "A parameter written as `...items` is called a ______ parameter and must be the last one.", "rest",
      "It collects the remaining arguments into an array."),
    Q("debug", "Why does this print `undefined` and how do you fix it?", "The block body needs `return`: `(n) => { return n * n; }` or `(n) => n * n`.",
      "Braces after `=>` start a function body.", code=r"""
const sq = (n) => { n * n };
console.log(sq(4));
"""),
    Q("output", "What does this print?", "`2 1`", "Each call to `counter()` creates a separate `count`; `a` was called twice, `b` once.", code=r"""
function counter() {
  let count = 0;
  return () => ++count;
}
const a = counter();
const b = counter();
a();
console.log(a(), b());
"""),
    Q("short", "What is a pure function and why is it easier to test?",
      "Its result depends only on its arguments and it has no side effects, so a test only needs to call it with inputs and compare the returned value.",
      "No hidden state or external setup is involved."),
    Q("mcq", "What error does unbounded recursion produce?", 0, "Each call uses stack space until the limit is reached.",
      options=["RangeError: Maximum call stack size exceeded", "TypeError: not a function", "SyntaxError", "It loops forever silently"]),
])

ASSIGN = L("Assignment: Password Strength Checker", 55, r"""
## Learning objectives

- decompose validation rules into small, pure, single-purpose predicate functions,
- pass functions inside an array and invoke them dynamically as callbacks,
- keep business logic isolated from console output and global mutable state.

## Design notes and testing checklist

Each predicate (`hasMinLength`, `hasUpper`, `hasLower`, `hasDigit`, `hasSymbol`) should depend strictly on its arguments and return a boolean. Test boundary cases explicitly: short passwords, lowercase-only passwords, passwords missing symbols, and short passwords containing symbols/digits so you confirm each rule contributes accurately to the 0–5 score.
""", assignment={
    "title": "Password strength checker",
    "brief": "Write a password strength checker built from small pure functions, and print a report for a list of sample passwords.",
    "requirements": [
        "Write separate predicate functions: `hasMinLength(pw, min = 8)`, `hasUpper(pw)`, `hasLower(pw)`, `hasDigit(pw)`, `hasSymbol(pw)` (any character that is not a letter or digit).",
        "Write `score(pw)` that returns the number of passed checks (0-5) using an array of the predicate functions (callbacks).",
        "Write `label(score)`: 0-2 weak, 3-4 medium, 5 strong.",
        "Print one line per password with the password masked as its first character followed by `*` for the rest, its score and label.",
        "Use no global mutable state; every function except the final printing loop must be pure.",
    ],
    "rubric": [("Correct predicate functions", 30), ("score uses an array of functions", 20),
               ("Correct labels and masking", 20), ("Pure functions, no global state", 15), ("Naming and readability", 15)],
    "hints": ["Loop over the characters with `for...of` and compare with `ch >= \"A\" && ch <= \"Z\"`.",
              "`pw[0] + \"*\".repeat(pw.length - 1)` masks a password."],
    "solution": C("Password checker reference solution", r"""
const isUpper = (ch) => ch >= "A" && ch <= "Z";
const isLower = (ch) => ch >= "a" && ch <= "z";
const isDigit = (ch) => ch >= "0" && ch <= "9";

function hasAny(pw, test) {
  for (const ch of pw) {
    if (test(ch)) return true;
  }
  return false;
}
const hasMinLength = (pw, min = 8) => pw.length >= min;
const hasUpper = (pw) => hasAny(pw, isUpper);
const hasLower = (pw) => hasAny(pw, isLower);
const hasDigit = (pw) => hasAny(pw, isDigit);
const hasSymbol = (pw) => hasAny(pw, (ch) => !isUpper(ch) && !isLower(ch) && !isDigit(ch));

const CHECKS = [hasMinLength, hasUpper, hasLower, hasDigit, hasSymbol];

function score(pw) {
  let passed = 0;
  for (const check of CHECKS) {
    if (check(pw)) passed++;
  }
  return passed;
}
function label(points) {
  if (points <= 2) return "weak";
  if (points <= 4) return "medium";
  return "strong";
}
const mask = (pw) => pw[0] + "*".repeat(pw.length - 1);

for (const pw of ["abc", "password1", "Password1", "Pa$$word2026", "SHORT!1"]) {
  const points = score(pw);
  console.log(`${mask(pw).padEnd(14)} ${points}/5 ${label(points)}`);
}
""", r"""
a**            1/5 weak
p********      3/5 medium
P********      4/5 medium
P***********   5/5 strong
S******        3/5 medium
""", r"""
- `hasAny` is a higher-order helper: each `has...` predicate passes it a different character test.
- `CHECKS` is an array of functions; `score` calls each one as a callback.
- `hasMinLength` is called by `score` with one argument, so the default `min = 8` applies.
- "SHORT!1" passes upper, digit and symbol: 3 points.
"""),
})

MODULE = M("Functions and Scope", "Declaring and calling functions, arrow functions, default and rest parameters, callbacks, scope, hoisting, pure functions and recursion.", [
    S("Concepts", "Functions, arrow functions and scope.", [L1, L2, L3]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
