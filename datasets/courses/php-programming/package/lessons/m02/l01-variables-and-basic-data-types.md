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

#### Example: Variables and their types

```php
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
```

Expected output:

```text
Name: Asha
Age next year: 22
int(21)
float(1.68)
bool(true)
NULL
string(4) "Asha"
double
float
```

- `declare(strict_types=1);` switches on strict type checking for function calls in this file. Every example in
  this course starts with it; Lesson 2 explains exactly what it changes.
- Lines 4-8 create five variables of five different types. No type is written anywhere: PHP takes it from the value.
- `"Name: $name\n"` is a double-quoted string, so `$name` is replaced by `Asha` and `\n` becomes a line break.
- `($age + 1)` is computed first because of the parentheses, then joined to the text with `.`.
- `var_dump` prints the type and the value. For the string it also prints the length, 4 bytes.
- `var_dump(null)` prints just `NULL`.
- `gettype()` uses the historical name `double`; `get_debug_type()` uses the modern name `float`.

#### Example: Single quotes, double quotes and braces

```php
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
```

Expected output:

```text
Single: $item costs $price\n
Double: coffee costs 3.5
Braces: coffees are popular
Total for 3: 10.5
Escaped dollar: $total
```

- The single-quoted string is printed exactly as written: no interpolation and `\n` stays as two characters.
  The `"\n"` after the comma is a separate double-quoted string that ends the line.
- In the double-quoted string `$item` and `$price` are replaced. A float like `3.5` prints without trailing zeros.
- `{$item}s` tells PHP the variable is `$item`; without braces PHP would look for a variable called `$items`.
- `$qty * $price` multiplies an `int` by a `float`, so `$total` is the float `10.5`.
- `\$` in a double-quoted string prints a literal dollar sign instead of starting a variable.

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
