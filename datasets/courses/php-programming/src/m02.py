"""Module 2: Variables, Data Types and Operators."""

from h import A, C, L, MOD, Q, links

# ---------------------------------------------------------------------------------------------------------
L1 = L(
    "Variables and Basic Data Types",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- create variables and follow PHP's naming rules,
- name the scalar types (`int`, `float`, `string`, `bool`) and the special value `null`,
- inspect any value with `var_dump()`, `gettype()` and `get_debug_type()`,
- choose between single-quoted and double-quoted strings and interpolate variables safely.

## What a variable is

A **variable** is a named box that holds a value while your script runs. In PHP every variable name starts with a
dollar sign, followed by a letter or underscore, then any mix of letters, digits and underscores:

```php
$city = "Pune";        // valid
$_count = 3;           // valid
$total2 = 99.5;        // valid
$2total = 10;          // INVALID: cannot start with a digit
$first-name = "Ravi";  // INVALID: '-' is the minus operator
```

You do not declare a variable before using it and you do not state its type. The first assignment creates it, and
the type is decided by the value you store. This is called **dynamic typing**. The same variable can later hold a
value of another type, although doing so on purpose usually makes code harder to read.

Variable names are **case-sensitive**: `$score`, `$Score` and `$SCORE` are three different variables. Function
names and keywords (`echo`, `if`, `function`) are not case-sensitive, but the convention in modern PHP is to
write them in lower case and to name variables in `camelCase` (`$orderTotal`, `$isActive`).

### Assignment

The `=` sign means *store the value on the right in the variable on the left*. It is not a statement of equality:

```php
$stock = 10;
$stock = $stock - 3;   // read 10, subtract 3, store 7
```

Reading a variable that was never assigned produces the warning `Undefined variable $x` and behaves as `null`.
Treat that warning as a bug: always assign before you read.

## PHP's types at a glance

| Type | Example literals | Used for |
|---|---|---|
| `int` | `42`, `-7`, `0x1F` (hex), `0b101` (binary), `1_000_000` | whole numbers, counters, ids |
| `float` | `3.14`, `-0.5`, `1.5e3` | measurements, prices in simple scripts |
| `string` | `'hello'`, `"hello"` | text of any length, also binary data |
| `bool` | `true`, `false` | yes/no decisions |
| `null` | `null` | "no value" |
| `array` | `[1, 2, 3]`, `["a" => 1]` | lists and maps (Module 5) |
| `object` | `new DateTime()` | instances of classes (Module 10) |

The first four are called **scalar** types because they hold one simple value. `null` is a type with exactly one
value: `null`. A variable holds `null` when you assign it explicitly, or when it was unset with `unset($x)`.

Underscores in numeric literals (`1_000_000`) are ignored by PHP; they only make large numbers easier to read.

## Inspecting values

When you are not sure what a variable contains, ask PHP:

| Function | Returns / prints | Typical use |
|---|---|---|
| `var_dump($x)` | prints type and value, e.g. `int(21)` or `string(4) "Asha"` | debugging |
| `gettype($x)` | old type names: `integer`, `double`, `string`, `boolean`, `NULL` | legacy code |
| `get_debug_type($x)` | modern names: `int`, `float`, `string`, `bool`, `null` | error messages, logs |
| `print_r($x)` | a human-readable form, mainly for arrays | quick look at arrays |

`var_dump` is the most precise: for strings it also shows the length in **bytes**, which matters later for
non-English text. Note that `gettype()` still reports a float as `double` for historical reasons.

## Printing with echo

`echo` writes text to the output (the terminal for CLI scripts, the browser for web pages). It accepts several
comma-separated values, and `"\n"` starts a new line. The dot `.` operator **concatenates** (joins) strings:

```php
echo "Hello", " ", "world", "\n";   // several arguments
echo "Hello" . " " . "world" . "\n"; // one string built with '.'
```

When you mix arithmetic and concatenation, put the arithmetic in parentheses: `"Next: " . ($age + 1)`.

## Single quotes versus double quotes

| Feature | `'single'` | `"double"` |
|---|---|---|
| Variables like `$name` replaced by their value | no | yes |
| Escape sequences `\n`, `\t`, `\$`, `\"` | no (only `\'` and `\\`) | yes |
| Speed | the same in practice | the same in practice |

Use single quotes for fixed text and double quotes when you want interpolation or `\n`. When a variable name is
followed directly by letters, wrap it in braces so PHP knows where the name ends: `"{$item}s"`.
""",
    code=[
        C("Variables and their types", r"""
<?php
declare(strict_types=1);

$name = "Asha";
$age = 21;
$height = 1.68;
$isStudent = true;
$nickname = null;

echo "Name: $name\n";
echo "Age next year: " . ($age + 1) . "\n";
var_dump($age);
var_dump($height);
var_dump($isStudent);
var_dump($nickname);
var_dump($name);
echo gettype($height), "\n";
echo get_debug_type($height), "\n";
""", r"""
Name: Asha
Age next year: 22
int(21)
float(1.68)
bool(true)
NULL
string(4) "Asha"
double
float
""", r"""
- `declare(strict_types=1);` switches on strict type checking for function calls in this file. Every example in
  this course starts with it; Lesson 2 explains exactly what it changes.
- Lines 4-8 create five variables of five different types. No type is written anywhere: PHP takes it from the value.
- `"Name: $name\n"` is a double-quoted string, so `$name` is replaced by `Asha` and `\n` becomes a line break.
- `($age + 1)` is computed first because of the parentheses, then joined to the text with `.`.
- `var_dump` prints the type and the value. For the string it also prints the length, 4 bytes.
- `var_dump(null)` prints just `NULL`.
- `gettype()` uses the historical name `double`; `get_debug_type()` uses the modern name `float`.
"""),
        C("Single quotes, double quotes and braces", r"""
<?php
declare(strict_types=1);

$item = "coffee";
$price = 3.5;
$qty = 3;

echo 'Single: $item costs $price\n', "\n";
echo "Double: $item costs $price\n";
echo "Braces: {$item}s are popular\n";

$total = $qty * $price;
echo "Total for $qty: $total\n";
echo "Escaped dollar: \$total\n";
""", r"""
Single: $item costs $price\n
Double: coffee costs 3.5
Braces: coffees are popular
Total for 3: 10.5
Escaped dollar: $total
""", r"""
- The single-quoted string is printed exactly as written: no interpolation and `\n` stays as two characters.
  The `"\n"` after the comma is a separate double-quoted string that ends the line.
- In the double-quoted string `$item` and `$price` are replaced. A float like `3.5` prints without trailing zeros.
- `{$item}s` tells PHP the variable is `$item`; without braces PHP would look for a variable called `$items`.
- `$qty * $price` multiplies an `int` by a `float`, so `$total` is the float `10.5`.
- `\$` in a double-quoted string prints a literal dollar sign instead of starting a variable.
"""),
    ],
    after=r"""
## Common mistakes

- **Forgetting the `$`.** `total = 5;` is a syntax error; PHP thinks `total` is a constant or function name.
- **Using a variable before assigning it.** PHP warns `Undefined variable` and continues with `null`, which hides
  bugs. Initialise counters and totals (`$sum = 0;`) before loops.
- **Expecting interpolation in single quotes.** `'Hello $name'` prints the dollar sign literally.
- **Writing `"$items"` when you mean `"{$item}s"`.** The longer variable name probably does not exist.
- **Mixing `.` and `+` without parentheses.** `"Age: " . $age + 1` is evaluated as `("Age: " . $age) + 1` in old
  versions and gives confusing results; in PHP 8 `+` binds tighter, but parentheses make intent clear.

## Key points

- Variables start with `$`, are case-sensitive and get their type from their value.
- Scalar types: `int`, `float`, `string`, `bool`; plus `null` for "no value".
- `var_dump` shows type and value; `get_debug_type` gives modern type names.
- Double quotes interpolate variables and escape sequences; single quotes do not.
""",
    links=links("variables", "types", "fcc"),
)

# ---------------------------------------------------------------------------------------------------------
L2 = L(
    "Type Juggling, Strict Types and Constants",
    45,
    r"""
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
""",
    code=[
        C("Automatic conversion and casts", r"""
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
""", r"""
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
""", r"""
- `"5" + 3`: the numeric string becomes an int, so the result is `int(8)`.
- `"2.5" * 2` becomes `2.5 * 2`; the result is a float even though it is whole, so `var_dump` shows `float(5)`.
- `10 / 4` is not exact and gives a float; `10 / 5` is exact and gives an int.
- `intdiv()` performs integer division and always returns an int (it truncates 2.5 to 2).
- `.` turns 5 into `"5"` and joins: a 3-byte string.
- `(int) "42abc"` reads the leading digits; `(int) 9.99` truncates to 9, it does not round.
- `"0"` is falsy, `"0.0"` is truthy, an empty array is falsy, and `false` as a string is the empty string.
- The last two lines show why floats need a tolerance: the direct comparison fails, the tolerance check passes.
"""),
        C("strict_types and TypeError", r"""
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
""", r"""
42
TypeError: double(): Argument #1 ($n) must be of type int, string given
42
""", r"""
- `function double(int $n): int` declares a function (Module 4) that requires an `int` and returns an `int`.
- `double(21)` passes an int and prints 42.
- `double("21")` passes a string. Because strict types are on, PHP refuses to convert it and throws a `TypeError`.
  Without `declare(strict_types=1)` the call would silently succeed.
- `try` / `catch` (Module 12) stops the error from ending the script. The message normally ends with
  `, called in <file> on line <n>`; `strstr(..., true)` keeps only the part before that so the output does not
  depend on where the file is saved.
- `double((int) "21")` converts explicitly first, which is the correct fix.
"""),
        C("Constants and integer limits", r"""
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
""", r"""
Library allows 5 loans
PHP major version: 8
Integer size: 8 bytes
Largest int: 9223372036854775807
float(9.223372036854776E+18)
bool(true)
bool(false)
""", r"""
- `const APP_NAME = "Library";` defines a constant at compile time; `define()` does the same at run time.
- Constants are used without `$` and can be passed to `echo` like any value.
- `PHP_MAJOR_VERSION`, `PHP_INT_SIZE` and `PHP_INT_MAX` are built-in constants.
- `PHP_INT_MAX + 1` does not fit in an int, so PHP returns a float; `var_dump` shows it in scientific notation.
- `defined()` checks whether a constant exists, which is useful before calling `define()` twice.
"""),
    ],
    after=r"""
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
""",
    links=links("juggling", "declarations", "constants"),
)

# ---------------------------------------------------------------------------------------------------------
L3 = L(
    "Operators and Expressions",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- use arithmetic, assignment, increment and string operators,
- compare values with `==`, `===`, `!=`, `!==`, `<`, `>` and the spaceship operator `<=>`,
- combine conditions with `&&`, `||`, `!` and `xor`,
- give default values with the ternary `?:` and the null coalescing operators `??` and `??=`,
- predict the order of evaluation using operator precedence.

## Arithmetic operators

| Operator | Meaning | Example | Result |
|---|---|---|---|
| `+` | addition | `17 + 5` | `22` |
| `-` | subtraction | `17 - 5` | `12` |
| `*` | multiplication | `17 * 5` | `85` |
| `/` | division | `17 / 5` | `3.4` |
| `%` | remainder (modulo) | `17 % 5` | `2` |
| `**` | power | `2 ** 10` | `1024` |
| `intdiv()` | integer division (function) | `intdiv(17, 5)` | `3` |

The result of `%` takes the sign of the **left** operand: `-17 % 5` is `-2`. Dividing or taking the remainder by
zero throws a `DivisionByZeroError`.

## Assignment and increment

Every arithmetic operator has a combined assignment form that updates a variable in place:
`$x += 5` means `$x = $x + 5`. The same exists for `-=`, `*=`, `/=`, `%=`, `**=` and, for strings, `.=`
(append). The `.=` form is the usual way to build up text in a loop.

`$i++` and `++$i` both add 1, but the expression value differs:

| Form | Value of the expression | Effect |
|---|---|---|
| `$i++` (post-increment) | the **old** value | then adds 1 |
| `++$i` (pre-increment) | the **new** value | adds 1 first |

Used as a statement on its own line, both behave identically.

## Comparison operators

| Operator | True when |
|---|---|
| `==` | equal **after** type juggling |
| `===` | equal **and** the same type (identical) |
| `!=` or `<>` | not equal after juggling |
| `!==` | not identical |
| `<`, `>`, `<=`, `>=` | ordered comparison |
| `<=>` | returns `-1`, `0` or `1` (less, equal, greater) |

`==` converts values before comparing, which leads to surprises: `5 == "5"` is true, `null == false` is true,
`"1" == "01"` is true because both are numeric strings. `===` performs no conversion and is the safer default.
PHP 8 fixed the most famous trap: `0 == "a"` used to be true and is now false, because a number is compared with
a non-numeric string as strings.

The **spaceship operator** `<=>` is mainly used for sorting (Module 5): it tells you in one step whether the left
value is smaller, equal or larger.

## Logical operators

| Operator | Meaning |
|---|---|
| `&&` / `and` | both true |
| <code>&#124;&#124;</code> / `or` | at least one true |
| `!` | not |
| `xor` | exactly one true |

`&&` and `||` **short-circuit**: if the left side already decides the answer, the right side is not evaluated.
This lets you write guards like `$user !== null && $user->isAdmin()`.

The word forms `and` / `or` have *lower* precedence than `=`, so `$ok = false or true;` stores `false` and then
evaluates `or` on the result. Always use `&&` and `||` in expressions.

## Ternary and null coalescing

```php
$label = $stock > 0 ? "In stock" : "Sold out";   // condition ? if-true : if-false
$name  = $input ?: "Guest";                      // short ternary: $input if truthy, else "Guest"
$theme = $settings["theme"] ?? "light";           // value if it exists and is not null, else default
$settings["lang"] ??= "en";                       // assign only if missing or null
```

The difference between `?:` and `??` matters: `?:` falls back for every falsy value (including `"0"` and `0`),
`??` only when the value is missing or `null`. `??` also never raises an "undefined" warning, which makes it the
right tool for optional array keys and input fields.

## Precedence

When an expression has several operators, precedence decides which runs first, just as in mathematics. From
higher to lower (simplified):

| Level | Operators |
|---|---|
| highest | `**` |
| | `++` `--` `!` casts |
| | `*` `/` `%` |
| | `+` `-` |
| | `.` (since PHP 8, lower than `+` and `-`) |
| | `<` `<=` `>` `>=` |
| | `==` `!=` `===` `!==` `<=>` |
| | `&&` |
| | <code>&#124;&#124;</code> |
| | `??` |
| | `? :` |
| | `=` `+=` `.=` ... |
| lowest | `and`, `xor`, `or` |

`**` is right-associative: `2 ** 3 ** 2` is `2 ** 9 = 512`. When in doubt, add parentheses; they cost nothing and
make the intent obvious to the next reader.
""",
    code=[
        C("Arithmetic and assignment operators", r"""
<?php
declare(strict_types=1);

$a = 17;
$b = 5;
echo "$a + $b = ", $a + $b, "\n";
echo "$a - $b = ", $a - $b, "\n";
echo "$a * $b = ", $a * $b, "\n";
echo "$a / $b = ", $a / $b, "\n";
echo "$a % $b = ", $a % $b, "\n";
echo "$a ** $b = ", $a ** $b, "\n";
echo "intdiv($a, $b) = ", intdiv($a, $b), "\n";
echo "-17 % 5 = ", -17 % 5, "\n";

$count = 10;
$count += 5;
$count -= 3;
$count *= 2;
$count /= 4;
echo "count = $count\n";

$message = "Hi";
$message .= " there";
echo $message, "\n";

$i = 5;
echo $i++, " then ", $i, "\n";
echo ++$i, "\n";
""", r"""
17 + 5 = 22
17 - 5 = 12
17 * 5 = 85
17 / 5 = 3.4
17 % 5 = 2
17 ** 5 = 1419857
intdiv(17, 5) = 3
-17 % 5 = -2
count = 6
Hi there
5 then 6
7
""", r"""
- Inside double quotes `$a` and `$b` are interpolated, so each line shows the expression and its value.
- `17 / 5` is not exact, so the result is the float 3.4; `intdiv` returns the whole part, 3.
- `-17 % 5` is -2: the remainder has the sign of the left operand.
- `$count` goes 10 -> 15 -> 12 -> 24 -> 6. `24 / 4` is exact, so it stays an int and prints `6`.
- `.=` appends to the existing string.
- `echo $i++` prints the old value 5 and then increments; the next `$i` is 6. `++$i` increments first and prints 7.
"""),
        C("Comparison: loose, strict and spaceship", r"""
<?php
declare(strict_types=1);

var_dump(5 == "5");
var_dump(5 === "5");
var_dump(5 != "5");
var_dump(5 !== "5");
var_dump(0 == "a");
var_dump("1" == "01");
var_dump("abc" == "ABC");
var_dump(null == false);
var_dump(null === false);
var_dump(1 <=> 2);
var_dump("b" <=> "a");
var_dump([1, 2] <=> [1, 2]);
""", r"""
bool(true)
bool(false)
bool(false)
bool(true)
bool(false)
bool(true)
bool(false)
bool(true)
bool(false)
int(-1)
int(1)
int(0)
""", r"""
- `5 == "5"` juggles the string to a number and finds them equal; `===` also checks the type and fails.
- `!=` and `!==` are simply the negations of `==` and `===`.
- `0 == "a"` is `false` in PHP 8: a number and a non-numeric string are compared as strings (`"0"` vs `"a"`).
- `"1" == "01"`: both are numeric strings, so they are compared as numbers (1 and 1).
- String comparison is case-sensitive, so `"abc" == "ABC"` is false.
- `null == false` is true after conversion, but they are different types, so `===` is false.
- `<=>` returns -1, 1 or 0. Arrays are compared element by element.
"""),
        C("Logic, defaults and precedence", r"""
<?php
declare(strict_types=1);

$age = 20;
$hasTicket = true;
var_dump($age >= 18 && $hasTicket);
var_dump(!$hasTicket || $age > 65);
var_dump(true xor true);

$stock = 0;
echo $stock > 0 ? "In stock" : "Sold out", "\n";

$settings = ["theme" => "dark", "pageSize" => 0];
$theme = $settings["theme"] ?? "light";
$lang = $settings["lang"] ?? "en";
echo "$theme $lang\n";
echo "pageSize with ?: ", $settings["pageSize"] ?: 20, "\n";
echo "pageSize with ?? ", $settings["pageSize"] ?? 20, "\n";

$settings["lang"] ??= "fr";
$settings["theme"] ??= "light";
echo $settings["lang"], " ", $settings["theme"], "\n";

echo 2 + 3 * 4 ** 2, "\n";
echo (2 + 3) * 4, "\n";
echo 2 ** 3 ** 2, "\n";

$ok = false or true;
var_dump($ok);
$ok = (false || true);
var_dump($ok);
""", r"""
bool(true)
bool(false)
bool(false)
Sold out
dark en
pageSize with ?: 20
pageSize with ?? 0
fr dark
50
20
512
bool(false)
bool(true)
""", r"""
- `&&` needs both sides true; `!$hasTicket` is false and `$age > 65` is false, so the `||` is false.
- `xor` is true only when exactly one side is true; with two trues it is false.
- The ternary picks `"Sold out"` because `$stock > 0` is false.
- `??` returns `"dark"` because the key exists and is not null, and `"en"` because `lang` is missing.
- `pageSize` is `0`: `?:` treats 0 as falsy and falls back to 20; `??` only checks for null, so it keeps 0.
- `??=` assigns `"fr"` to the missing `lang` key but leaves the existing `theme` alone.
- `4 ** 2` runs first (16), then `3 * 16` (48), then `2 + 48` = 50. Parentheses change it to 20.
- `2 ** 3 ** 2` is right-associative: `3 ** 2` = 9, then `2 ** 9` = 512.
- `$ok = false or true;` assigns `false` first because `=` binds tighter than `or`. With `||` the result is `true`.
"""),
    ],
    after=r"""
## Common mistakes

- **Writing `=` instead of `==` in a condition.** `if ($x = 5)` assigns 5 and is always true.
- **Using `==` with mixed types.** Prefer `===` unless you deliberately want conversion.
- **Using `and` / `or` in assignments.** Their low precedence silently changes the meaning.
- **Using `?:` for optional values that may legitimately be `0` or `""`.** Use `??` instead.
- **Forgetting that `.` and `+` are different.** `"3" + "4"` is 7, `"3" . "4"` is `"34"`.

## Key points

- `%` keeps the sign of the left operand; `intdiv` gives integer division.
- `$i++` evaluates to the old value, `++$i` to the new one.
- `===` compares value and type; `<=>` returns -1, 0 or 1.
- `??` and `??=` handle missing or null values without warnings.
- Use parentheses whenever precedence is not obvious.
""",
    links=links("operators", "comparison_ops", "precedence"),
)

# ---------------------------------------------------------------------------------------------------------
PRACTICE = L(
    "Practice: Variables, Types and Operators",
    60,
    r"""
## Learning objectives

- Apply variables, types and operators to small calculations.
- Read and fix type-related bugs.
- Format numeric results for people to read.

Work through the exercises in order. Write each program in its own file (for example `ex1.php`) and run it with
`php ex1.php`. Compare your output with the expected output, then read the solution.

## Exercise 1 (beginner): temperature converter

Store a temperature of 25 degrees Celsius in a variable. Compute Fahrenheit with `F = C * 9 / 5 + 32` and Kelvin
with `K = C + 273.15`, and print:

```text
25 C = 77 F
25 C = 298.15 K
```

## Exercise 2 (intermediate): type report

Create four variables: `$quantity = "12"` (a string from a form), `$unitPrice = 2.5`, `$inStock = "0"` and
`$discount = null`. Print the `get_debug_type` of each, convert `$quantity` to an int with a cast, compute the
total, decide whether the item is in stock using a boolean cast, and use `??` to apply a default discount of 0.

## Exercise 3 (advanced): time breakdown

Given `$seconds = 100000`, compute days, hours, minutes and remaining seconds using `intdiv` and `%`, and print
`100000 seconds = 1 day(s), 3 hour(s), 46 minute(s), 40 second(s)`.

## Exercise 4 (debugging): the broken total

This program should print `Three items` and `Total: 59.97`, but it has three problems. Find them before you look
at the solution.

```php
<?php
declare(strict_types=1);

$price = 19.99
$quantity = "3";
if ($quantity === 3) {
    echo "Three items";
}
$total = $price * $quantity;
echo "Total: $total";
```

Problems:

1. A missing semicolon after `19.99` causes a parse error (`syntax error, unexpected variable "$quantity"`).
2. `$quantity` is the string `"3"`, so `$quantity === 3` (string vs int) is always false. Convert the input once,
   with `(int)`, then compare with `===`.
3. No `\n` is printed, so both lines run together.

## Exercise 5 (real-world scenario): invoice line

A shop sells 3 chairs at 249.50 each. The customer gets a 10% discount and then 18% tax is added on the
discounted amount. Print a clear breakdown with two decimals, using constants for the rates and
`number_format($value, 2)` to display money.
""",
    code=[
        C("Solution 1: temperature converter", r"""
<?php
declare(strict_types=1);

$celsius = 25;
$fahrenheit = $celsius * 9 / 5 + 32;
$kelvin = $celsius + 273.15;

echo "$celsius C = $fahrenheit F\n";
echo "$celsius C = $kelvin K\n";
""", r"""
25 C = 77 F
25 C = 298.15 K
""", r"""
- `25 * 9` is 225, `225 / 5` is exactly 45 (an int), plus 32 gives 77.
- Adding the float 273.15 makes `$kelvin` a float, printed as 298.15.
"""),
        C("Solution 2: type report", r"""
<?php
declare(strict_types=1);

$quantity = "12";
$unitPrice = 2.5;
$inStock = "0";
$discount = null;

echo get_debug_type($quantity), " ", get_debug_type($unitPrice), " ",
    get_debug_type($inStock), " ", get_debug_type($discount), "\n";

$qty = (int) $quantity;
$total = $qty * $unitPrice;
$available = (bool) $inStock;
$appliedDiscount = $discount ?? 0;

echo "Quantity as int: $qty\n";
echo "Total: $total\n";
echo "In stock: ", $available ? "yes" : "no", "\n";
echo "Discount: $appliedDiscount\n";
""", r"""
string float string null
Quantity as int: 12
Total: 30
In stock: no
Discount: 0
""", r"""
- Form input always arrives as strings, which is why `$quantity` and `$inStock` are strings.
- `(int) "12"` gives 12; `12 * 2.5` is the float 30.0, which `echo` prints as `30`.
- `(bool) "0"` is `false`: `"0"` is one of the falsy strings.
- `$discount ?? 0` replaces the `null` with 0.
"""),
        C("Solution 3: time breakdown", r"""
<?php
declare(strict_types=1);

$seconds = 100000;
$days = intdiv($seconds, 86400);
$rest = $seconds % 86400;
$hours = intdiv($rest, 3600);
$rest %= 3600;
$minutes = intdiv($rest, 60);
$secs = $rest % 60;

echo "$seconds seconds = $days day(s), $hours hour(s), $minutes minute(s), $secs second(s)\n";
""", r"""
100000 seconds = 1 day(s), 3 hour(s), 46 minute(s), 40 second(s)
""", r"""
- A day has 86400 seconds: `intdiv` gives 1 whole day and `%` leaves 13600 seconds.
- 13600 contains 3 whole hours (10800), leaving 2800; `%=` updates `$rest` in place.
- 2800 seconds are 46 minutes (2760) and 40 seconds.
"""),
        C("Solution 4: the fixed total", r"""
<?php
declare(strict_types=1);

$price = 19.99;
$quantity = (int) "3";
if ($quantity === 3) {
    echo "Three items\n";
}
$total = $price * $quantity;
echo "Total: $total\n";
""", r"""
Three items
Total: 59.97
""", r"""
- The semicolon is restored after `19.99`.
- The input is converted once with `(int)`, so the strict comparison with the int 3 succeeds.
- `19.99 * 3` is printed as 59.97 (echo rounds the tiny float error for display).
"""),
        C("Solution 5: invoice line", r"""
<?php
declare(strict_types=1);

const DISCOUNT_RATE = 0.10;
const TAX_RATE = 0.18;

$unitPrice = 249.50;
$quantity = 3;

$subtotal = $unitPrice * $quantity;
$discount = $subtotal * DISCOUNT_RATE;
$taxable = $subtotal - $discount;
$tax = $taxable * TAX_RATE;
$total = $taxable + $tax;

echo "Subtotal: ", number_format($subtotal, 2), "\n";
echo "Discount: -", number_format($discount, 2), "\n";
echo "Taxable:  ", number_format($taxable, 2), "\n";
echo "Tax 18%:  ", number_format($tax, 2), "\n";
echo "Total:    ", number_format($total, 2), "\n";
""", r"""
Subtotal: 748.50
Discount: -74.85
Taxable:  673.65
Tax 18%:  121.26
Total:    794.91
""", r"""
- Constants hold the two rates so they are defined once and named clearly.
- The calculation keeps full precision; only the display is rounded with `number_format(..., 2)`, which also
  always shows two decimals (`748.50` instead of `748.5`).
- The tax is 121.257, displayed as 121.26; the total 794.907 is displayed as 794.91.
"""),
    ],
    after=r"""
## Check yourself

- Could you explain, for each solution, which values are ints, which are floats and why?
- In Exercise 5, what changes if the store keeps prices in integer cents (24950)? Try rewriting it that way.
""",
)

# ---------------------------------------------------------------------------------------------------------
QUIZ = L(
    "Quiz: Variables, Types and Operators",
    25,
    r"""
## Learning objectives

- Check your understanding of variables, types, conversions, constants and operators.

Answer every question before you read the answer key at the end.
""",
    quiz=[
        Q("mcq", "Which of these is a valid PHP variable name?",
          2, "Variable names start with `$` followed by a letter or underscore. `$2nd` starts with a digit and `$first-name` contains a minus sign; `total` has no `$`.",
          options=["`$2nd`", "`$first-name`", "`$_total`", "`total`"]),
        Q("output", "What does this print?", "`float(5)`",
          "`\"2.5\"` is a numeric string converted to 2.5; `2.5 * 2` is a float even though the value is whole.",
          code='<?php\nvar_dump("2.5" * 2);'),
        Q("multi", "Which values are falsy in PHP?", [0, 1, 3, 5],
          "Falsy values are `false`, `0`, `0.0`, `\"\"`, `\"0\"`, `[]` and `null`. The string `\"0.0\"` and a string containing a space are truthy.",
          options=["`\"0\"`", "`[]`", "`\"0.0\"`", "`null`", "`\" \"`", "`0.0`"]),
        Q("truefalse", "`declare(strict_types=1);` makes `\"5\" + 3` throw a TypeError.", False,
          "Strict types only affect arguments and return values of function calls. Operators still juggle types, so `\"5\" + 3` is 8."),
        Q("output", "What does this print?", "`5 6 7`",
          "`$i++` evaluates to the old value 5, then `$i` is 6, then `++$i` increments first and gives 7.",
          code='<?php\n$i = 5;\necho $i++, " ", $i, " ", ++$i;'),
        Q("mcq", "What is the value of `$x` after `$x = false or true;`?", 1,
          "`=` has higher precedence than `or`, so `false` is assigned first; the `or` result is thrown away.",
          options=["`true`", "`false`", "`null`", "a parse error"]),
        Q("fill", "Complete the line so `$lang` becomes `\"en\"` when the key `lang` is missing or null, without a warning: `$lang = $settings[\"lang\"] ____ \"en\";`",
          "`??`", "The null coalescing operator returns the left value if it exists and is not null, otherwise the right one, and never warns about a missing key."),
        Q("debug", "This check never prints `Adult`, even for the input `\"18\"`. Why, and how do you fix it?",
          "`$age` is the string `\"18\"` and `===` compares type as well as value, so string vs int is false. Convert once: `$age = (int) $_GET[\"age\"];` (or `(int) \"18\"`) before comparing.",
          "Strict comparison never converts types. Convert input explicitly at the point where it enters the program, then use `===`.",
          code='<?php\n$age = "18";\nif ($age === 18) {\n    echo "Adult";\n}'),
        Q("output", "What does this print?", "`-1 0 1`",
          "The spaceship operator returns -1 when the left side is smaller, 0 when equal and 1 when larger.",
          code='<?php\necho 3 <=> 7, " ", 7 <=> 7, " ", 9 <=> 7;'),
        Q("short", "Why should you not compare `0.1 + 0.2` with `0.3` using `==`, and what should you do instead?",
          "Floats are binary approximations; `0.1 + 0.2` is 0.30000000000000004, so `==` is false. Compare with a tolerance (`abs($a - $b) < 1e-9`) or use integer cents for money.",
          "Many decimal fractions cannot be stored exactly in binary floating point, so tiny errors make exact equality unreliable."),
    ],
)

# ---------------------------------------------------------------------------------------------------------
ASSIGN = L(
    "Assignment: Shopping Cart Calculator",
    90,
    r"""
## Learning objectives

- Combine variables, constants, operators and formatted output into a complete program.
- Apply defaults with `??` and decisions with the ternary operator.

Read the brief, write your own program, and only then compare it with the reference solution.
""",
    assignment=A(
        "Shopping Cart Calculator",
        r"""
Write `cart.php`, which prints a receipt for a cart of three items. Store each item's name, unit price and
quantity in variables. Store the tax rate (8%), the free-shipping threshold (50.00) and the shipping fee (4.99)
in constants. The order may contain an optional coupon amount in an array `$order = ["coupon" => 5.0];` (the key
can be missing; your program must then use 0). Shipping is free when the subtotal (before the coupon) is at
least the threshold. Tax is charged on the subtotal minus the coupon and rounded to two decimals. Print every
line with two decimals and aligned columns using `printf`.

Expected output for the given data:

```text
Notebook     4 x    3.25 =    13.00
Pen         10 x    1.10 =    11.00
Backpack     1 x   24.90 =    24.90
Subtotal:                     48.90
Coupon:                       -5.00
Tax (8%):                      3.51
Shipping:                      4.99
Total:                        52.40
```

`printf("%-10s %3d x %7.2f = %8.2f\n", $name, $qty, $price, $lineTotal)` prints one line: `%-10s` is a string
left-aligned in 10 characters, `%3d` an integer right-aligned in 3, `%7.2f` a float with 2 decimals in 7
characters. Module 6 covers `printf` in depth.
""",
        [
            "Use `declare(strict_types=1);` and at least three constants (tax rate, threshold, shipping fee).",
            "Store each item's name, price and quantity in variables and compute each line total.",
            "Read the coupon with `??` so a missing key means 0.",
            "Decide the shipping fee with the ternary operator.",
            "Round the tax to two decimals with `round()` before adding it to the total.",
            "Print the receipt exactly in the format shown, using `printf` for alignment.",
            "Use no `if` statements (they come in Module 3); express every decision with operators.",
        ],
        [
            ("Correct line totals and subtotal", 20),
            ("Coupon read with ?? and applied correctly (also works when the key is removed)", 15),
            ("Shipping decided with the ternary operator and constants", 15),
            ("Tax computed on the right amount and rounded to 2 decimals", 15),
            ("Output exactly matches the required format and alignment", 20),
            ("Readable code: meaningful names, constants instead of magic numbers, strict types", 15),
        ],
        [
            "Compute everything first, then print: it keeps the calculation and the layout separate.",
            "Test the missing-coupon case by deleting the `coupon` key: the total must become 57.80.",
            "`round(3.512, 2)` gives 3.51.",
        ],
        C("cart.php", r"""
<?php
declare(strict_types=1);

const TAX_RATE = 0.08;
const FREE_SHIPPING_THRESHOLD = 50.0;
const SHIPPING_FEE = 4.99;

$item1Name = "Notebook";
$item1Price = 3.25;
$item1Qty = 4;
$item2Name = "Pen";
$item2Price = 1.10;
$item2Qty = 10;
$item3Name = "Backpack";
$item3Price = 24.90;
$item3Qty = 1;
$order = ["coupon" => 5.0];

$line1 = $item1Price * $item1Qty;
$line2 = $item2Price * $item2Qty;
$line3 = $item3Price * $item3Qty;
$subtotal = $line1 + $line2 + $line3;

$coupon = $order["coupon"] ?? 0.0;
$taxable = $subtotal - $coupon;
$tax = round($taxable * TAX_RATE, 2);
$shipping = $subtotal >= FREE_SHIPPING_THRESHOLD ? 0.0 : SHIPPING_FEE;
$total = $taxable + $tax + $shipping;

printf("%-10s %3d x %7.2f = %8.2f\n", $item1Name, $item1Qty, $item1Price, $line1);
printf("%-10s %3d x %7.2f = %8.2f\n", $item2Name, $item2Qty, $item2Price, $line2);
printf("%-10s %3d x %7.2f = %8.2f\n", $item3Name, $item3Qty, $item3Price, $line3);
printf("%-26s %8.2f\n", "Subtotal:", $subtotal);
printf("%-26s %8.2f\n", "Coupon:", -$coupon);
printf("%-26s %8.2f\n", "Tax (8%):", $tax);
printf("%-26s %8.2f\n", "Shipping:", $shipping);
printf("%-26s %8.2f\n", "Total:", $total);
""", r"""
Notebook     4 x    3.25 =    13.00
Pen         10 x    1.10 =    11.00
Backpack     1 x   24.90 =    24.90
Subtotal:                     48.90
Coupon:                       -5.00
Tax (8%):                      3.51
Shipping:                      4.99
Total:                        52.40
""", r"""
- The three constants replace magic numbers and make the rules easy to change.
- Line totals and the subtotal (48.90) are computed before anything is printed.
- `$order["coupon"] ?? 0.0` gives 5.0 here and 0.0 if the key is removed.
- Tax is 8% of 43.90 = 3.512, rounded to 3.51 before it is added.
- The subtotal is below 50.00, so the ternary chooses the 4.99 fee.
- `%-26s` pads each label to 26 characters so all amounts line up under the line totals; `%` inside a
  `printf` format would start a conversion, but here it is only in an argument, so `Tax (8%):` prints as is.
"""),
    ),
)

MODULE = MOD(
    "Variables, Data Types and Operators",
    "How PHP stores values: variables, scalar types, type juggling and strict types, constants, and every "
    "operator you need for calculations, comparisons and defaults.",
    [L1, L2, L3],
    PRACTICE,
    QUIZ,
    ASSIGN,
    concepts_title="Values, Types and Operators",
    concepts_desc="Variables, data types, conversions, constants and operators.",
)
