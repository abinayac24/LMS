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

#### Example: Arithmetic and assignment operators

```php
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
```

Expected output:

```text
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
```

- Inside double quotes `$a` and `$b` are interpolated, so each line shows the expression and its value.
- `17 / 5` is not exact, so the result is the float 3.4; `intdiv` returns the whole part, 3.
- `-17 % 5` is -2: the remainder has the sign of the left operand.
- `$count` goes 10 -> 15 -> 12 -> 24 -> 6. `24 / 4` is exact, so it stays an int and prints `6`.
- `.=` appends to the existing string.
- `echo $i++` prints the old value 5 and then increments; the next `$i` is 6. `++$i` increments first and prints 7.

#### Example: Comparison: loose, strict and spaceship

```php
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
```

Expected output:

```text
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
```

- `5 == "5"` juggles the string to a number and finds them equal; `===` also checks the type and fails.
- `!=` and `!==` are simply the negations of `==` and `===`.
- `0 == "a"` is `false` in PHP 8: a number and a non-numeric string are compared as strings (`"0"` vs `"a"`).
- `"1" == "01"`: both are numeric strings, so they are compared as numbers (1 and 1).
- String comparison is case-sensitive, so `"abc" == "ABC"` is false.
- `null == false` is true after conversion, but they are different types, so `===` is false.
- `<=>` returns -1, 1 or 0. Arrays are compared element by element.

#### Example: Logic, defaults and precedence

```php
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
```

Expected output:

```text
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
```

- `&&` needs both sides true; `!$hasTicket` is false and `$age > 65` is false, so the `||` is false.
- `xor` is true only when exactly one side is true; with two trues it is false.
- The ternary picks `"Sold out"` because `$stock > 0` is false.
- `??` returns `"dark"` because the key exists and is not null, and `"en"` because `lang` is missing.
- `pageSize` is `0`: `?:` treats 0 as falsy and falls back to 20; `??` only checks for null, so it keeps 0.
- `??=` assigns `"fr"` to the missing `lang` key but leaves the existing `theme` alone.
- `4 ** 2` runs first (16), then `3 * 16` (48), then `2 + 48` = 50. Parentheses change it to 20.
- `2 ** 3 ** 2` is right-associative: `3 ** 2` = 9, then `2 ** 9` = 512.
- `$ok = false or true;` assigns `false` first because `=` binds tighter than `or`. With `||` the result is `true`.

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
