## Learning objectives

By the end of this lesson you will be able to:

- predict how PHP converts values automatically (type juggling) in arithmetic and string operations,
- convert values explicitly with casts such as `(int)` and `(string)`,
- list the values that count as `false` in a boolean context,
- explain what `declare(strict_types=1)` changes, and what it does not,
- define constants with `const` and `define()` and use built-in constants such as `PHP_INT_MAX`.

## Type juggling

PHP converts values automatically when an operator needs a particular type. This is called **type juggling**.

| Expression | Result | Why |
|---|---|---|
| `"5" + 3` | `int(8)` | `+` needs numbers, `"5"` is a numeric string |
| `"2.5" * 2` | `float(5)` | `"2.5"` becomes the float 2.5 |
| `10 / 4` | `float(2.5)` | `/` always produces a float unless the result is a whole number |
| `10 / 5` | `int(2)` | both ints and the division is exact |
| `"10" . 5` | `string(3) "105"` | `.` needs strings, so 5 becomes `"5"` |

A **numeric string** is a string that looks like a number (`"42"`, `" 42"`, `"4.2e1"`). Since PHP 8, a string
that is not numeric at all (`"abc"`) used in arithmetic throws a `TypeError`, and a string that only *starts*
with a number (`"42abc"`) gives a warning. Relying on juggling for user input is therefore fragile: convert and
validate input explicitly (Module 7 shows how).

## Explicit conversion: casts

A **cast** converts a value on purpose. It never produces a warning, so use it only when you know the conversion
is what you want.

```php
(int) "42abc"    // 42   (reads leading digits)
(int) 9.99       // 9    (truncates toward zero, does not round)
(float) "3.5"    // 3.5
(string) 12      // "12"
(bool) "0"       // false
(array) "x"      // ["x"]
```

The functions `intval()`, `floatval()`, `strval()` and `boolval()` do the same job as the casts. To round instead
of truncating, use `round()`, `floor()` or `ceil()`.

## Truthy and falsy values

`if`, `while`, `!`, `&&` and `||` need a boolean. When they get another type, PHP converts it. These values are
**falsy** (become `false`); everything else is **truthy**:

| Type | Falsy value |
|---|---|
| bool | `false` |
| int | `0` |
| float | `0.0` |
| string | `""` (empty) and `"0"` |
| array | `[]` (empty) |
| null | `null` |

Watch out for the string `"0"`: it is falsy, but `"0.0"` and `" "` (a space) are truthy.

## Floats are approximations

Floats are stored in binary, so many decimal fractions (like 0.1) cannot be stored exactly. `0.1 + 0.2` is
really `0.30000000000000004`. `echo` rounds for display and prints `0.3`, but a comparison `0.1 + 0.2 == 0.3` is
`false`. Practical rules:

- compare floats with a tolerance: `abs($a - $b) < 0.000001`,
- round only for display (`round($x, 2)`, `number_format($x, 2)`),
- for money in real systems store whole cents as integers (`1999` instead of `19.99`).

## declare(strict_types=1)

By default PHP also juggles values passed to functions: a function that declares an `int` parameter accepts the
string `"21"` and quietly converts it. Putting `declare(strict_types=1);` as the **first statement of a file**
turns this off for calls made from that file: the argument must already have the declared type (one exception:
an `int` is accepted where a `float` is expected). A wrong type throws a `TypeError`.

Strict types affect **only function arguments and return values**. They do not change how operators such as `+`
or `.` juggle values. Most professional code bases enable strict types in every file because errors appear
where they are made instead of far away.

## Constants

A **constant** is a name for a value that never changes during the script. Constants have no `$`, are by
convention written in `UPPER_CASE`, and can be used anywhere, including inside functions.

| Way | Example | Notes |
|---|---|---|
| `const` | `const TAX_RATE = 0.18;` | at the top level or in a class; value fixed at compile time |
| `define()` | `define("MAX_LOANS", 5);` | a function call, so it can run inside an `if` |
| built-in | `PHP_INT_MAX`, `PHP_EOL`, `PHP_VERSION`, `M_PI` | always available |

Trying to change a constant is an error. Constants are ideal for configuration values (tax rates, limits) that
would otherwise appear as unexplained "magic numbers" throughout your code.

## Integer limits

On 64-bit systems an `int` is 8 bytes (`PHP_INT_SIZE`) and the largest value is `PHP_INT_MAX`
(9223372036854775807). If a calculation goes beyond it, PHP does not wrap around; it switches to a `float`,
silently losing precision.

#### Example: Automatic conversion and casts

```php
<?php
declare(strict_types=1);

var_dump("5" + 3);
var_dump("2.5" * 2);
var_dump(10 / 4);
var_dump(10 / 5);
var_dump(intdiv(10, 4));
var_dump("10" . 5);
var_dump((int) "42abc");
var_dump((int) 9.99);
var_dump((bool) "0");
var_dump((bool) "0.0");
var_dump((bool) []);
var_dump((string) false);
var_dump(0.1 + 0.2 == 0.3);
var_dump(abs((0.1 + 0.2) - 0.3) < 0.000001);
```

Expected output:

```text
int(8)
float(5)
float(2.5)
int(2)
int(2)
string(3) "105"
int(42)
int(9)
bool(false)
bool(true)
bool(false)
string(0) ""
bool(false)
bool(true)
```

- `"5" + 3`: the numeric string becomes an int, so the result is `int(8)`.
- `"2.5" * 2` becomes `2.5 * 2`; the result is a float even though it is whole, so `var_dump` shows `float(5)`.
- `10 / 4` is not exact and gives a float; `10 / 5` is exact and gives an int.
- `intdiv()` performs integer division and always returns an int (it truncates 2.5 to 2).
- `.` turns 5 into `"5"` and joins: a 3-byte string.
- `(int) "42abc"` reads the leading digits; `(int) 9.99` truncates to 9, it does not round.
- `"0"` is falsy, `"0.0"` is truthy, an empty array is falsy, and `false` as a string is the empty string.
- The last two lines show why floats need a tolerance: the direct comparison fails, the tolerance check passes.

#### Example: strict_types and TypeError

```php
<?php
declare(strict_types=1);

function double(int $n): int
{
    return $n * 2;
}

echo double(21), "\n";

try {
    echo double("21"), "\n";
} catch (TypeError $e) {
    $message = strstr($e->getMessage(), ', called', true);
    echo "TypeError: ", $message, "\n";
}

echo double((int) "21"), "\n";
```

Expected output:

```text
42
TypeError: double(): Argument #1 ($n) must be of type int, string given
42
```

- `function double(int $n): int` declares a function (Module 4) that requires an `int` and returns an `int`.
- `double(21)` passes an int and prints 42.
- `double("21")` passes a string. Because strict types are on, PHP refuses to convert it and throws a `TypeError`.
  Without `declare(strict_types=1)` the call would silently succeed.
- `try` / `catch` (Module 12) stops the error from ending the script. The message normally ends with
  `, called in <file> on line <n>`; `strstr(..., true)` keeps only the part before that so the output does not
  depend on where the file is saved.
- `double((int) "21")` converts explicitly first, which is the correct fix.

#### Example: Constants and integer limits

```php
<?php
declare(strict_types=1);

const APP_NAME = "Library";
define("MAX_LOANS", 5);

echo APP_NAME, " allows ", MAX_LOANS, " loans\n";
echo "PHP major version: ", PHP_MAJOR_VERSION, "\n";
echo "Integer size: ", PHP_INT_SIZE, " bytes\n";
echo "Largest int: ", PHP_INT_MAX, "\n";
var_dump(PHP_INT_MAX + 1);
var_dump(defined("MAX_LOANS"));
var_dump(defined("MIN_LOANS"));
```

Expected output:

```text
Library allows 5 loans
PHP major version: 8
Integer size: 8 bytes
Largest int: 9223372036854775807
float(9.223372036854776E+18)
bool(true)
bool(false)
```

- `const APP_NAME = "Library";` defines a constant at compile time; `define()` does the same at run time.
- Constants are used without `$` and can be passed to `echo` like any value.
- `PHP_MAJOR_VERSION`, `PHP_INT_SIZE` and `PHP_INT_MAX` are built-in constants.
- `PHP_INT_MAX + 1` does not fit in an int, so PHP returns a float; `var_dump` shows it in scientific notation.
- `defined()` checks whether a constant exists, which is useful before calling `define()` twice.

## Common mistakes

- **Trusting automatic conversion of input.** `"12 apples" + 1` gives a warning and 13. Validate and cast input.
- **Thinking `(int)` rounds.** `(int) 2.99` is 2. Use `round()` when you need rounding.
- **Comparing floats with `==`.** Use a tolerance or work in integer cents.
- **Putting `declare(strict_types=1)` after other code.** It must be the very first statement of the file,
  otherwise PHP reports a fatal error.
- **Assuming strict types affect operators.** `"5" + 3` still works in strict mode; only function calls are checked.
- **Writing `$MAX_LOANS`.** Constants have no dollar sign; `$MAX_LOANS` is an unrelated (undefined) variable.

## Key points

- Operators juggle types; casts convert explicitly and silently.
- Falsy: `false`, `0`, `0.0`, `""`, `"0"`, `[]`, `null`.
- Floats are approximate: never compare them with `==`.
- `declare(strict_types=1)` makes function argument and return types strict in that file.
- Use constants for fixed configuration values.
