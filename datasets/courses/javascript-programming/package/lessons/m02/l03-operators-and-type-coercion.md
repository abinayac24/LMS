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

#### Example: Arithmetic, assignment and increments

```js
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
```

Expected output:

```text
9 5 14 3.5 1 49
a is now 20
5 7 7
8080 3
```

- `a += 3` makes 10, `a *= 2` makes 20.
- `i++` returns 5 and makes `i` 6; `++i` makes it 7 and returns 7.
- `??=` assigned because `port` was `undefined`. `||=` replaced `retries` because `0` is falsy, which may not be
  what you want: with `??=` the value `0` would have been kept.

#### Example: Equality, coercion and short-circuit operators

```js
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
```

Expected output:

```text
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
```

- Loose `==` converts types; strict `===` does not.
- `+` with a string concatenates; `-` converts to numbers.
- String comparison is character by character: `"1"` comes before `"9"`, and `"Z"` (code 90) before `"a"` (97).
- `user && user.name` stops at `user` because it is falsy and returns `null`, avoiding an error.
- `&&` binds tighter than `||`, so the last expression is `true || (false && false)`.
