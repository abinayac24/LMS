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

#### Example: typeof for every kind of value

```js
const values = [42, 3.5, "text", true, undefined, null, 10n, Symbol("id"), { a: 1 }, [1, 2], function f() {}];
for (const v of values) {
  console.log(String(typeof v).padEnd(10), Array.isArray(v) ? "(array)" : "");
}
```

Expected output:

```text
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
```

- `for (const v of values)` visits each array element (loops are module 3).
- `padEnd(10)` pads the type name; when the second argument is an empty string, `console.log` still prints the
  separating space, which is trailing whitespace and invisible in the output.
- `null` reports `"object"`; only `Array.isArray` recognises the array.

#### Example: Numbers: precision, NaN and Infinity

```js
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
```

Expected output:

```text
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
```

- Binary floating point cannot represent 0.1 exactly, so the sum has a tiny error.
- Comparing with a tolerance is the correct way to check "close enough".
- `NaN === NaN` is `false`; `Number.isNaN` is the reliable test.
- BigInt literals end with `n` and keep full precision.
- `/` always gives a decimal result; `Math.floor` rounds down. `Math.round` rounds halves up towards positive
  infinity, so `-2.5` becomes `-2`.

#### Example: Explicit conversions and truthiness

```js
console.log(Number("42"), Number(""), Number("4a"), Number(true), Number(null));
console.log(parseInt("42px", 10), parseFloat("3.75kg"));
console.log(String(123) + "!", String(null), `${undefined}`);
const samples = [0, 1, "", "0", "false", null, undefined, NaN, [], {}];
console.log(samples.map((v) => Boolean(v)).join(" "));
```

Expected output:

```text
42 0 NaN 1 0
42 3.75
123! null undefined
false true false true true false false false true true
```

- `Number("")` is `0` and `Number(null)` is `0`; these quirks are why input should be validated.
- `parseInt`/`parseFloat` stop at the first character that cannot belong to a number.
- `samples.map(...)` builds a new array of booleans (module 5) and `join(" ")` turns it into one line.
- Strings `"0"` and `"false"` and the empty array/object are truthy.
