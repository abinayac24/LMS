from h import C, L, Q, S, M, links

L1 = L("Variables with let, const and var", 35, r"""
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
""", code=[
    C("let, const and reassignment", r"""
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
""", r"""
visitors: 3
site: Book Corner
shelf: [ 'novel', 'atlas' ]
notSetYet: undefined
TypeError: Assignment to constant variable.
""", r"""
- `visitors += 2` is short for `visitors = visitors + 2`.
- `shelf.push` changes the array the constant points to; that is allowed.
- `console.log` shows arrays with spaces inside the brackets and strings in single quotes; this is Node.js's display
  format, not JavaScript syntax you must type.
- `try { ... } catch (err)` (module 11) catches the error so the program can print it and continue.
"""),
    C("Block scope, shadowing and the temporal dead zone", r"""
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
""", r"""
inside block: inner
outside block: outer
var ignores blocks
undefined
ReferenceError: Cannot access 'early' before initialization
""", r"""
- The inner `level` shadows the outer one only inside `{ }`.
- `leaky` was declared with `var`, so it is visible after the `if` block. `tidy` is not: `typeof` of an undeclared
  name returns `"undefined"` instead of throwing, which makes it handy for this demonstration.
- `early` is in its temporal dead zone when it is read, so a `ReferenceError` is thrown.
"""),
], links=links("let", "const", "grammar"))

L2 = L("Data Types and typeof", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- name the seven primitive types and the object type,
- use `typeof` and know its two famous quirks,
- explain how numbers work, including `NaN`, `Infinity` and floating-point rounding,
- convert between strings, numbers and booleans explicitly.

## Primitive types

JavaScript values are either **primitives** (simple, immutable values) or **objects**.

| Type | Examples | Notes |
|---|---|---|
| number | `42`, `3.14`, `-7`, `NaN`, `Infinity` | one type for integers and decimals (64-bit floating point) |
| bigint | `9007199254740993n` | whole numbers of any size; note the `n` |
| string | `"hi"`, `'hi'`, `` `hi` `` | text, immutable |
| boolean | `true`, `false` | |
| undefined | `undefined` | "no value assigned yet" |
| null | `null` | "intentionally empty" |
| symbol | `Symbol("id")` | unique identifiers (advanced) |

Everything else is an **object**: plain objects `{}`, arrays `[]`, functions, dates, maps and so on.

## `typeof`

`typeof value` returns a string naming the type. Two results surprise everyone:

- `typeof null` is `"object"`. This is a bug from the first version of JavaScript that can never be fixed without
  breaking the web. Test for null with `value === null`.
- `typeof` of a function is `"function"`, even though functions are objects.

To check for an array use `Array.isArray(value)`, because `typeof []` is `"object"`.

## Numbers

All ordinary numbers are IEEE 754 double-precision floating point values. Consequences:

- Integers are exact up to `Number.MAX_SAFE_INTEGER` (2^53 - 1 = 9007199254740991). Beyond that, use `BigInt`.
- Many decimal fractions cannot be stored exactly: `0.1 + 0.2` is `0.30000000000000004`. For money, calculate in
  whole cents or round for display with `toFixed`.
- Division by zero does not throw: `1 / 0` is `Infinity`.
- An impossible numeric result is `NaN` ("not a number"), for example `Number("abc")` or `0 / 0`. `NaN` is not equal to
  anything, not even itself; test with `Number.isNaN(x)`.

## Strings

Strings may use single quotes, double quotes or backticks. Backticks allow `${}` interpolation and line breaks.
Strings are immutable: methods such as `toUpperCase` return a new string. Module 7 is all about strings.

## `undefined` versus `null`

`undefined` means "nothing was assigned": an unset variable, a missing property, a function without `return`.
`null` is a value you assign on purpose to say "empty". APIs differ in which they use; your own code should be
consistent.

## Explicit conversion

| Goal | Use | Example |
|---|---|---|
| to number | `Number(x)` | `Number("42")` is `42`, `Number("")` is `0`, `Number("4a")` is `NaN` |
| parse a leading number | `parseInt(s, 10)`, `parseFloat(s)` | `parseInt("42px", 10)` is `42` |
| to string | `String(x)` or `` `${x}` `` | `String(null)` is `"null"` |
| to boolean | `Boolean(x)` | see falsy values below |

The **falsy** values are `false`, `0`, `-0`, `0n`, `""`, `null`, `undefined` and `NaN`. Every other value is
**truthy**, including `"0"`, `"false"`, `[]` and `{}`. Conditions (`if`, `while`) convert to boolean with these rules.

## Common mistakes

- **Testing `x === NaN`**: always false. Use `Number.isNaN(x)`.
- **Assuming `typeof x === "object"` means a non-null object.** Check `x !== null` too.
- **Using `parseInt` without a radix**, or on values like `"0.0000005"`, where it gives surprising results. Prefer
  `Number(...)` for whole-string conversion.
- **Comparing floating-point results with `===`.** Compare with a tolerance (`Math.abs(a - b) < 1e-9`) or use integers.
""", code=[
    C("typeof for every kind of value", r"""
const values = [42, 3.5, "text", true, undefined, null, 10n, Symbol("id"), { a: 1 }, [1, 2], function f() {}];
for (const v of values) {
  console.log(String(typeof v).padEnd(10), Array.isArray(v) ? "(array)" : "");
}
""", r"""
number
number
string
boolean
undefined
object
bigint
symbol
object
object     (array)
function
""", r"""
- `for (const v of values)` visits each array element (loops are module 3).
- `padEnd(10)` pads the type name; when the second argument is an empty string, `console.log` still prints the
  separating space, which is trailing whitespace and invisible in the output.
- `null` reports `"object"`; only `Array.isArray` recognises the array.
"""),
    C("Numbers: precision, NaN and Infinity", r"""
console.log(0.1 + 0.2);
console.log((0.1 + 0.2).toFixed(2));
console.log(10 + 20 === 30);
console.log(Math.abs(0.1 + 0.2 - 0.3) < 1e-9);
console.log(1 / 0, -1 / 0);
console.log(Number("abc"), Number.isNaN(Number("abc")));
console.log(NaN === NaN);
console.log(Number.MAX_SAFE_INTEGER);
console.log(9007199254740993n + 1n);
console.log(7 / 2, Math.floor(7 / 2), Math.round(2.5), Math.round(-2.5));
""", r"""
0.30000000000000004
0.30
true
true
Infinity -Infinity
NaN true
false
9007199254740991
9007199254740994n
3.5 3 3 -2
""", r"""
- Binary floating point cannot represent 0.1 exactly, so the sum has a tiny error.
- Comparing with a tolerance is the correct way to check "close enough".
- `NaN === NaN` is `false`; `Number.isNaN` is the reliable test.
- BigInt literals end with `n` and keep full precision.
- `/` always gives a decimal result; `Math.floor` rounds down. `Math.round` rounds halves up towards positive
  infinity, so `-2.5` becomes `-2`.
"""),
    C("Explicit conversions and truthiness", r"""
console.log(Number("42"), Number(""), Number("4a"), Number(true), Number(null));
console.log(parseInt("42px", 10), parseFloat("3.75kg"));
console.log(String(123) + "!", String(null), `${undefined}`);
const samples = [0, 1, "", "0", "false", null, undefined, NaN, [], {}];
console.log(samples.map((v) => Boolean(v)).join(" "));
""", r"""
42 0 NaN 1 0
42 3.75
123! null undefined
false true false true true false false false true true
""", r"""
- `Number("")` is `0` and `Number(null)` is `0`; these quirks are why input should be validated.
- `parseInt`/`parseFloat` stop at the first character that cannot belong to a number.
- `samples.map(...)` builds a new array of booleans (module 5) and `join(" ")` turns it into one line.
- Strings `"0"` and `"false"` and the empty array/object are truthy.
"""),
], links=links("datastructs", "grammar", "traversy_crash"))

L3 = L("Operators and Type Coercion", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- use arithmetic, assignment, comparison, logical and nullish operators,
- explain the difference between `==` and `===` and why to prefer `===`,
- predict implicit type coercion with `+` and comparisons,
- use operator precedence and parentheses correctly.

## Arithmetic

| Operator | Meaning | Example | Result |
|---|---|---|---|
| `+` | addition / string concatenation | `7 + 2` | `9` |
| `-` `*` `/` | subtraction, multiplication, division | `7 / 2` | `3.5` |
| `%` | remainder | `7 % 2` | `1` |
| `**` | exponent | `2 ** 10` | `1024` |
| `++` / `--` | increment / decrement | `i++` | adds 1 |

`x++` returns the old value then increments; `++x` increments then returns the new value. Use them as standalone
statements to avoid confusion.

## Assignment shortcuts

`+=`, `-=`, `*=`, `/=`, `%=`, `**=` combine an operation and assignment. The logical assignments `||=`, `&&=` and
`??=` assign only in some cases: `options.port ??= 8080` sets a default only if `port` is `null` or `undefined`.

## Comparison

`<`, `>`, `<=`, `>=` compare numbers, or strings in dictionary (Unicode code unit) order: `"apple" < "banana"` is
true, but `"Zebra" < "apple"` is also true because upper-case letters come first, and `"10" < "9"` is true because
strings compare character by character.

### Strict versus loose equality

- `===` and `!==` (**strict**) compare without conversion: different types are never equal.
- `==` and `!=` (**loose**) convert types first with complicated rules: `0 == ""` is true, `"1" == 1` is true,
  `null == undefined` is true, `[] == false` is true.

Always use `===` and `!==`. The single common exception some teams allow is `x == null`, which matches both `null`
and `undefined`.

## Implicit coercion with `+`

If either operand of `+` is a string, the other is converted to a string and they are joined. Other arithmetic
operators convert to numbers.

```js
"5" + 1   // "51"
"5" - 1   // 4
"5" * "2" // 10
1 + 2 + "3" // "33"  (left to right: 3, then "3" + "3")
"1" + 2 + 3 // "123"
```

When values come from input (always strings), convert them explicitly with `Number(...)` before adding.

## Logical operators

`&&` (and), `||` (or) and `!` (not). `&&` and `||` **short-circuit** and return one of their operands, not
necessarily a boolean:

- `a || b` returns `a` if it is truthy, otherwise `b`.
- `a && b` returns `a` if it is falsy, otherwise `b`.
- `a ?? b` (nullish coalescing) returns `a` unless it is `null` or `undefined`.

The difference between `||` and `??` matters for valid falsy values: `0 || 10` is `10`, but `0 ?? 10` is `0`.

## The conditional (ternary) operator

`condition ? valueIfTrue : valueIfFalse` is an expression, useful inside template literals and assignments.

## Precedence

Multiplication before addition, comparison before logical operators, `&&` before `||`, assignment last. When in
doubt, add parentheses: they cost nothing and make intent clear. Mixing `??` with `||` or `&&` without parentheses is
a syntax error on purpose.

## Common mistakes

- **`=` instead of `===` in a condition**: `if (x = 5)` assigns and is always truthy.
- **Adding input strings**: `"2" + "3"` is `"23"`.
- **Using `||` for defaults when 0 or "" are valid values**; use `??`.
- **Comparing numeric strings** (`"10" < "9"`); convert first.
""", code=[
    C("Arithmetic, assignment and increments", r"""
let a = 7;
const b = 2;
console.log(a + b, a - b, a * b, a / b, a % b, a ** b);
a += 3;
a *= 2;
console.log("a is now", a);
let i = 5;
const before = i++;
const after = ++i;
console.log(before, after, i);
let options = { port: undefined, retries: 0 };
options.port ??= 8080;
options.retries ||= 3;
console.log(options.port, options.retries);
""", r"""
9 5 14 3.5 1 49
a is now 20
5 7 7
8080 3
""", r"""
- `a += 3` makes 10, `a *= 2` makes 20.
- `i++` returns 5 and makes `i` 6; `++i` makes it 7 and returns 7.
- `??=` assigned because `port` was `undefined`. `||=` replaced `retries` because `0` is falsy, which may not be
  what you want: with `??=` the value `0` would have been kept.
"""),
    C("Equality, coercion and short-circuit operators", r"""
console.log(1 == "1", 1 === "1");
console.log(0 == "", 0 === "");
console.log(null == undefined, null === undefined);
console.log("5" + 1, "5" - 1, 1 + 2 + "3", "1" + 2 + 3);
console.log("10" < "9", 10 < 9, Number("10") < Number("9"));
console.log("Zebra" < "apple");
const count = 0;
console.log(count || 10, count ?? 10);
const user = null;
console.log(user && user.name);
console.log("" || "default", "set" || "default");
const age = 17;
console.log(age >= 18 ? "adult" : "minor");
console.log(2 + 3 * 4, (2 + 3) * 4, true || false && false);
""", r"""
true false
true false
true false
51 4 33 123
true false false
true
10 0
null
default set
minor
14 20 true
""", r"""
- Loose `==` converts types; strict `===` does not.
- `+` with a string concatenates; `-` converts to numbers.
- String comparison is character by character: `"1"` comes before `"9"`, and `"Z"` (code 90) before `"a"` (97).
- `user && user.name` stops at `user` because it is falsy and returns `null`, avoiding an error.
- `&&` binds tighter than `||`, so the last expression is `true || (false && false)`.
"""),
], links=links("operators"))

PRACTICE = L("Practice: Variables, Types and Operators", 45, r"""
## Learning objectives

- practise declarations, conversions and operators,
- predict coercion results before running code,
- fix type-related bugs.

## Exercise 1 (beginner): Temperature converter

Store a Celsius temperature in a `const` and print it in Fahrenheit (`F = C * 9 / 5 + 32`) and Kelvin
(`K = C + 273.15`), each with one decimal.

## Exercise 2 (beginner): Predict first

Without running, write down what each line prints, then check with the solution.

```js
console.log(typeof "5" + 5);
console.log(3 > 2 > 1);
console.log("3" * "4");
console.log(null ?? "none", undefined || "none", 0 ?? "none");
```

Answers: `string5` (typeof binds tighter, then string + number); `false` (`3 > 2` is `true`, and `true > 1` compares
`1 > 1`); `12`; `none none 0`.

## Exercise 3 (intermediate): Time breakdown

Given `totalSeconds = 98765`, print it as days, hours, minutes and seconds using `Math.floor` and `%`.

## Exercise 4 (debugging): The shopping total that is too big

```js
const priceInput = "19.99";
const shippingInput = "5";
let total = priceInput + shippingInput;
console.log("Total: " + total);
```

It prints `Total: 19.995`. Both inputs are strings, so `+` concatenates them. Convert with `Number(...)` before adding
and format with `toFixed(2)`.

## Exercise 5 (advanced): Real-world scenario, safe settings

A configuration object may contain `{ timeout: 0, retries: undefined, name: "" }`. Write code that applies the
defaults `timeout = 30`, `retries = 3`, `name = "service"` but keeps any value the user set explicitly, including
`0` and `""`. Print the final settings. Then explain why `||` would be wrong here.
""", code=[
    C("Solution 1: temperature converter", r"""
const celsius = 21.5;
const fahrenheit = celsius * 9 / 5 + 32;
const kelvin = celsius + 273.15;
console.log(`${celsius} C = ${fahrenheit.toFixed(1)} F`);
console.log(`${celsius} C = ${kelvin.toFixed(1)} K`);
""", r"""
21.5 C = 70.7 F
21.5 C = 294.6 K
""", r"""
- 21.5 * 9 / 5 + 32 = 70.7; 21.5 + 273.15 = 294.65, which `toFixed(1)` shows as `294.6` here because 294.65 is stored
  as 294.649999..., a direct effect of floating-point representation.
"""),
    C("Solution 2: predict first", r"""
console.log(typeof "5" + 5);
console.log(3 > 2 > 1);
console.log("3" * "4");
console.log(null ?? "none", undefined || "none", 0 ?? "none");
""", r"""
string5
false
12
none none 0
""", r"""
- See the answers in the exercise text.
"""),
    C("Solution 3: time breakdown", r"""
const totalSeconds = 98765;
const days = Math.floor(totalSeconds / 86400);
const hours = Math.floor((totalSeconds % 86400) / 3600);
const minutes = Math.floor((totalSeconds % 3600) / 60);
const seconds = totalSeconds % 60;
console.log(`${totalSeconds} s = ${days} d ${hours} h ${minutes} min ${seconds} s`);
""", r"""
98765 s = 1 d 3 h 26 min 5 s
""", r"""
- 86400 seconds in a day: 98765 - 86400 = 12365 left; 12365 / 3600 = 3 hours, remainder 1565; 1565 / 60 = 26 minutes,
  remainder 5 seconds.
"""),
    C("Solution 4: fixed shopping total", r"""
const priceInput = "19.99";
const shippingInput = "5";
const total = Number(priceInput) + Number(shippingInput);
console.log("Total: " + total.toFixed(2));
""", r"""
Total: 24.99
""", r"""
- Converting both inputs to numbers first makes `+` add instead of concatenate.
"""),
    C("Solution 5: defaults with ??", r"""
const userSettings = { timeout: 0, retries: undefined, name: "" };
const settings = {
  timeout: userSettings.timeout ?? 30,
  retries: userSettings.retries ?? 3,
  name: userSettings.name ?? "service",
};
console.log(settings);
const wrong = { timeout: userSettings.timeout || 30, name: userSettings.name || "service" };
console.log(wrong);
""", r"""
{ timeout: 0, retries: 3, name: '' }
{ timeout: 30, name: 'service' }
""", r"""
- `??` only replaces `null`/`undefined`, so the explicit `0` and `""` survive.
- `||` replaces every falsy value, silently overriding the user's choices.
"""),
])

QUIZ = L("Quiz: Variables, Types and Operators", 20, r"""
## Learning objectives

- check your understanding of declarations, types, conversions and operators.
""", quiz=[
    Q("mcq", "Which declaration should be your default choice for a value that is never reassigned?", 2,
      "`const` documents that the binding never changes; switch to `let` only when you reassign.",
      options=["var", "let", "const", "static"]),
    Q("output", "What does this print?", "`object`", "A historical quirk: `typeof null` is `\"object\"`.",
      code='console.log(typeof null);'),
    Q("output", "What does this print?", "`2 + 2 = 22`",
      "The template part is a string; `\"2 + 2 = \" + 2` would also concatenate. Inside `${}` the expression is `a + b` where `b` is the string \"2\", so `2 + \"2\"` is `\"22\"`.",
      code=r"""
const a = 2;
const b = "2";
console.log(`2 + 2 = ${a + b}`);
"""),
    Q("multi", "Which values are falsy?", [0, 2, 4],
      "The falsy values are false, 0, -0, 0n, \"\", null, undefined and NaN. `\"0\"` and `[]` are truthy.",
      options=["0", "\"0\"", "\"\"", "[]", "NaN"]),
    Q("truefalse", "`NaN === NaN` evaluates to true.", False, "NaN is not equal to anything; use `Number.isNaN`."),
    Q("fill", "To give `port` a default only when it is null or undefined, write `const p = port ______ 8080;`", "`??`",
      "Nullish coalescing keeps valid falsy values such as 0."),
    Q("debug", "This program should print `Total: 15` but prints `Total: 105`. Why?",
      "`input` is a string, so `+` concatenates. Use `Number(input) + 5`.",
      "Values from input are strings; convert before arithmetic.", code=r"""
const input = "10";
console.log("Total: " + (input + 5));
"""),
    Q("mcq", "What happens when you run `const x = 1; x = 2;`?", 1,
      "Reassigning a const binding throws at runtime.",
      options=["x becomes 2", "TypeError: Assignment to constant variable.", "x stays 1 silently", "SyntaxError at load time"]),
    Q("short", "Explain in one sentence why `0.1 + 0.2 === 0.3` is false.",
      "Numbers are binary floating point, so 0.1 and 0.2 are stored as approximations and their sum is 0.30000000000000004.",
      "Compare with a tolerance or work in integers (e.g. cents)."),
    Q("output", "What does this print?", "`true false`",
      "`==` converts \"\" to 0; `===` sees different types.", code='console.log(0 == "", 0 === "");'),
])

ASSIGN = L("Assignment: Electricity Bill Calculator", 50, r"""
## Learning objectives

- convert string inputs explicitly with `Number(...)` before performing arithmetic,
- compute progressive tiered pricing cleanly using `Math.min` and `Math.max`,
- format currency values to two decimal places with `.toFixed(2)` and apply numeric operators and the ternary operator in one program.

## Design notes and edge cases

Meter readings arrive as strings from web forms or CSV files, so never rely on implicit `+` coercion when adding or subtracting. Check your tier logic mentally on boundary usages (`0`, `100`, `300`, `422` units) to confirm no tier ever becomes negative, and compare your formatted output line by line against the reference run.
""", assignment={
    "title": "Electricity bill calculator",
    "brief": "Readings arrive as strings (as they would from a form). Compute an electricity bill with tiered prices and print a clear statement.",
    "requirements": [
        "Start from `const previousReading = \"12450\"` and `const currentReading = \"12872\"` (strings) and convert them explicitly.",
        "Units used = current - previous. Tier prices: first 100 units at 0.12, next 200 at 0.15, everything above 300 at 0.20.",
        "Add a fixed service charge of 4.50 and 5% tax on the total of energy plus service charge.",
        "Print each tier's units and cost, the subtotal, tax and total with two decimals.",
        "Print a final line `Usage level: high` if units exceed 400, otherwise `Usage level: normal`, using the ternary operator.",
    ],
    "rubric": [("Correct explicit conversion of inputs", 15), ("Correct tier calculation", 30),
               ("Correct service charge, tax and total", 20), ("Clear formatted output with two decimals", 20),
               ("Ternary usage line and code readability", 15)],
    "hints": ["`Math.min(units, 100)` gives the units in tier 1.",
              "`Math.max(0, Math.min(units - 100, 200))` gives tier 2 units."],
    "solution": C("Electricity bill reference solution", r"""
const previousReading = "12450";
const currentReading = "12872";
const SERVICE_CHARGE = 4.5;
const TAX_RATE = 0.05;

const units = Number(currentReading) - Number(previousReading);
const tier1 = Math.min(units, 100);
const tier2 = Math.max(0, Math.min(units - 100, 200));
const tier3 = Math.max(0, units - 300);

const cost1 = tier1 * 0.12;
const cost2 = tier2 * 0.15;
const cost3 = tier3 * 0.2;
const subtotal = cost1 + cost2 + cost3 + SERVICE_CHARGE;
const tax = subtotal * TAX_RATE;

console.log(`Units used: ${units}`);
console.log(`Tier 1: ${tier1} units = ${cost1.toFixed(2)}`);
console.log(`Tier 2: ${tier2} units = ${cost2.toFixed(2)}`);
console.log(`Tier 3: ${tier3} units = ${cost3.toFixed(2)}`);
console.log(`Service charge: ${SERVICE_CHARGE.toFixed(2)}`);
console.log(`Subtotal: ${subtotal.toFixed(2)}`);
console.log(`Tax (5%): ${tax.toFixed(2)}`);
console.log(`Total: ${(subtotal + tax).toFixed(2)}`);
console.log(`Usage level: ${units > 400 ? "high" : "normal"}`);
""", r"""
Units used: 422
Tier 1: 100 units = 12.00
Tier 2: 200 units = 30.00
Tier 3: 122 units = 24.40
Service charge: 4.50
Subtotal: 70.90
Tax (5%): 3.55
Total: 74.45
Usage level: high
""", r"""
- `Math.min`/`Math.max` clamp each tier so negative units never appear for small usages.
- 12 + 30 + 24.4 + 4.5 = 70.9; 5% is 3.545, displayed as 3.55 (stored as 3.5450000000000004); the total 74.445 is
  displayed as 74.45.
"""),
})

MODULE = M("Variables, Data Types and Operators", "Declaring values with let and const, JavaScript's types, numbers and conversions, and operators including equality and coercion.", [
    S("Concepts", "Variables, types and operators.", [L1, L2, L3]),
    S("Practice", "Graded exercises with solutions.", [PRACTICE]),
    S("Assessment", "Quiz and assignment.", [QUIZ, ASSIGN]),
])
