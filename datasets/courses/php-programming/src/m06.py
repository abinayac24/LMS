"""Module 6: Strings and Regular Expressions."""
from h import C, L, Q, A, MOD, links

L1 = L("String Basics: Quotes, Interpolation and Heredoc", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose between single-quoted, double-quoted, heredoc and nowdoc strings,
- insert variables and array elements into strings with interpolation,
- join strings with the concatenation operators `.` and `.=`,
- use escape sequences correctly and read individual characters of a string.

## What a string is in PHP

A **string** is a sequence of bytes. PHP does not store a separate "character" type: one letter is simply a
string of length one. Strings are used for almost everything a web application handles: form input, HTML
output, file contents, JSON, SQL queries and log messages. Because of that, string handling is one of the
most important everyday skills in PHP.

PHP offers four ways to write a string literal. They differ in how they treat variables and backslashes.

| Syntax | Variables replaced? | Escape sequences such as `\n`? | Typical use |
|---|---|---|---|
| `'single quotes'` | No | Only `\'` and `\\` | Fixed text, array keys, SQL with placeholders |
| `"double quotes"` | Yes | Yes (`\n`, `\t`, `\$`, `\"`, `\u{...}`) | Messages that contain values |
| Heredoc `<<<EOT` | Yes | Yes | Multi-line templates (emails, HTML fragments) |
| Nowdoc `<<<'EOT'` | No | No | Multi-line literal text (code samples, raw data) |

## Single and double quotes

In a single-quoted string, what you type is what you get, apart from `\'` (a quote) and `\\` (a backslash):

```php
echo 'Total: $price\n';   // prints: Total: $price\n   (literally)
echo "Total: $price\n";   // prints the value of $price and then a newline
```

Double quotes understand escape sequences:

| Sequence | Meaning |
|---|---|
| `\n` | New line |
| `\t` | Tab |
| `\\` | One backslash |
| `\$` | A literal dollar sign |
| `\"` | A double quote |
| `\u{1F600}` | A Unicode code point written as UTF-8 |

## Interpolation

Interpolation means PHP replaces a variable name inside a double-quoted string or heredoc with its value.
Simple variables work directly. For array elements, object properties or anything ambiguous, wrap the
expression in curly braces: `{$expression}`.

```php
$name = "Asha";
$scores = ["math" => 91];
echo "Hello $name";              // Hello Asha
echo "Math: {$scores['math']}";  // Math: 91
echo "{$name}s are here";        // Ashas are here (braces end the name clearly)
```

Without braces, `"$names are here"` would look for a variable called `$names`. The braces form is always
safe, so many teams use it everywhere.

Function calls are **not** interpolated: `"Total: count($items)"` prints the words literally. Compute the
value first, or use concatenation.

## Concatenation

The dot operator `.` joins two strings. `.=` appends to an existing variable, which is the usual way to
build a longer text piece by piece:

```php
$line = "Name: " . $name;
$line .= " (student)";
```

Numbers are converted to strings automatically when concatenated: `"Age: " . 21` gives `"Age: 21"`. Be
careful with the precedence of `.` and arithmetic: since PHP 8, `+` and `-` bind tighter than `.`, so
`"Sum: " . 2 + 3` evaluates `2 + 3` first and prints `Sum: 5`. Parentheses still make the intent clearer.

## Heredoc and nowdoc

A heredoc starts with `<<<` followed by an identifier and ends with the same identifier on its own line.
Since PHP 7.3 the closing identifier may be indented; that indentation is removed from every line of the
body, so you can keep heredocs aligned with your code.

```php
$html = <<<HTML
    <p>Welcome, {$user['name']}!</p>
    HTML;
```

A nowdoc uses quotes around the identifier (`<<<'TXT'`) and behaves like a single-quoted string: no
interpolation and no escapes. It is perfect for text that contains many `$` signs.

## Accessing characters and length

`strlen()` returns the number of **bytes**. For plain English text that is also the number of letters. You can
read one byte with an index, starting at 0, and negative indexes count from the end:

```php
$word = "PHP8";
echo $word[0];    // P
echo $word[-1];   // 8
```

For text with accents or non-Latin letters (UTF-8), one visible character can use several bytes. The next
lesson shows the `mb_` functions for that case.
""", code=[
    C("Quotes and interpolation", r"""
<?php
declare(strict_types=1);

$name = "Asha";
$course = ["code" => "PHP-101", "hours" => 70];
$price = 49.5;

echo 'Single: Hello $name\n', "\n";
echo "Double: Hello $name\n";
echo "Course {$course['code']} takes {$course['hours']} hours\n";
echo "Price: \$" . $price . "\n";
echo "Tab\tseparated\tvalues\n";

$line = "Report";
$line .= " for ";
$line .= $name;
echo $line, "\n";
echo "Length of name: " . strlen($name) . "\n";
echo "First letter: {$name[0]}, last letter: {$name[-1]}\n";
""", "Single: Hello $name\\n\nDouble: Hello Asha\nCourse PHP-101 takes 70 hours\nPrice: $49.5\nTab\tseparated\tvalues\nReport for Asha\nLength of name: 4\nFirst letter: A, last letter: a\n", r"""
- The single-quoted string prints `$name` and `\n` literally; the newline after it comes from the separate `"\n"` argument (`echo` accepts several arguments separated by commas).
- `"Double: Hello $name\n"` replaces `$name` with `Asha` and ends the line.
- Array elements inside a string need braces: `{$course['code']}`.
- `\$` prints a dollar sign; the float `49.5` is converted to the string `49.5` by concatenation.
- `\t` inserts real tab characters between the words.
- `.=` appends to `$line` twice, building `Report for Asha`.
- `strlen` counts 4 bytes; `$name[0]` and `$name[-1]` read the first and last characters.
"""),
    C("Heredoc and nowdoc templates", r"""
<?php
declare(strict_types=1);

$order = ["id" => 1042, "customer" => "Ravi", "total" => 89.9];

$email = <<<MAIL
    Dear {$order['customer']},
    your order #{$order['id']} has been received.
    Amount due: {$order['total']} EUR
    MAIL;

$raw = <<<'TXT'
    Variables like $order stay as written here.
    Even \n is not an escape.
    TXT;

echo $email, "\n";
echo "---\n";
echo $raw, "\n";
""", r"""
Dear Ravi,
your order #1042 has been received.
Amount due: 89.9 EUR
---
Variables like $order stay as written here.
Even \n is not an escape.
""", r"""
- `<<<MAIL` opens a heredoc; the closing `MAIL;` is indented by four spaces, so four spaces are removed from every body line.
- Inside the heredoc, `{$order['customer']}` and the other expressions are interpolated just as in double quotes.
- `<<<'TXT'` (quoted identifier) is a nowdoc: `$order` and `\n` are printed exactly as typed.
- Neither template ends with a newline of its own, so the program adds `"\n"` after each `echo`.
"""),
], after=r"""
## Common mistakes

- **Expecting variables in single quotes.** `'Hello $name'` never interpolates. Use double quotes or concatenation.
- **Forgetting braces around array elements with quoted keys.** `"$row['name']"` is a parse error; write `"{$row['name']}"`.
- **Using `+` to join strings.** `"3" + "4"` is the number `7`, and `"a" + "b"` throws a `TypeError`. Use `.`.
- **Writing text after the heredoc closing identifier on the same line** other than `;`, `,` or `)`. The closer must end the heredoc cleanly.
- **Confusing bytes and characters.** `strlen("café")` is 5, not 4, because `é` uses two bytes in UTF-8.

## Key points

- Single quotes are literal; double quotes and heredocs interpolate and understand escapes.
- Use `{$expr}` for anything more complex than a plain variable.
- Build long text with `.=`; use heredoc for multi-line templates and nowdoc for raw text.
""", links=links("strings", "string_funcs"))

L2 = L("Essential String Functions and Formatting", 60, r"""
## Learning objectives

By the end of this lesson you will be able to:

- search, extract and replace parts of strings,
- split text into arrays and join arrays back into text,
- change case, trim whitespace and pad values into aligned columns,
- format numbers and tables with `sprintf`, `printf` and `number_format`,
- handle UTF-8 text correctly with the `mb_` functions.

## Searching

| Function | Returns | Example | Result |
|---|---|---|---|
| `str_contains($h, $n)` | bool | `str_contains("invoice.pdf", ".pdf")` | `true` |
| `str_starts_with($h, $n)` | bool | `str_starts_with("https://x", "https")` | `true` |
| `str_ends_with($h, $n)` | bool | `str_ends_with("a.csv", ".csv")` | `true` |
| `strpos($h, $n)` | int or `false` | `strpos("hello", "l")` | `2` |
| `stripos($h, $n)` | int or `false` | case-insensitive `strpos` | |
| `substr_count($h, $n)` | int | `substr_count("banana", "a")` | `3` |

`strpos` returns the **position** of the first match or `false` when there is none. Because position `0` is a
valid answer, always compare with `!== false`:

```php
if (strpos($text, "PHP") !== false) { /* found, even at position 0 */ }
```

In PHP 8, prefer `str_contains` when you only need yes or no; it removes that classic bug.

## Extracting and replacing

`substr($string, $start, $length)` returns a part of a string. A negative start counts from the end, and the
length is optional:

```php
substr("2026-12-14", 0, 4);     // "2026"
substr("report.final.pdf", -3); // "pdf"
```

`str_replace($search, $replace, $subject)` replaces every occurrence. Both `$search` and `$replace` may be
arrays, which replaces several things in one call. `str_ireplace` ignores case.

## Changing case and trimming

| Function | Effect |
|---|---|
| `strtolower`, `strtoupper` | All letters lower/upper case |
| `ucfirst`, `lcfirst` | First letter upper/lower case |
| `ucwords` | First letter of every word upper case |
| `trim`, `ltrim`, `rtrim` | Remove whitespace (or given characters) from both/left/right ends |

`trim` is essential for form input: users often type a trailing space without noticing. `trim($s, "/")`
removes slashes instead of whitespace.

## Splitting and joining

`explode($separator, $string)` cuts a string into an array; `implode($glue, $array)` joins an array into a
string. Together they are the simplest way to process comma-separated values, tags or path segments.

```php
$tags = explode(",", "php,web,backend");   // ["php", "web", "backend"]
echo implode(" | ", $tags);                  // php | web | backend
```

`str_split($s, 3)` cuts into chunks of a fixed length; `wordwrap` breaks long text into lines.

## Padding and repeating

`str_pad($value, $width, $pad, $type)` fills a string to a given width. `STR_PAD_RIGHT` is the default,
`STR_PAD_LEFT` aligns numbers to the right and `STR_PAD_BOTH` centres. `str_repeat("-", 20)` draws a line.

## Formatting with sprintf and printf

`sprintf` returns a formatted string, `printf` prints it directly. The format string contains
**conversion specifications** that start with `%`:

| Specifier | Meaning | Example | Output |
|---|---|---|---|
| `%s` | string | `sprintf("%s!", "Hi")` | `Hi!` |
| `%d` | integer | `sprintf("%d", 42)` | `42` |
| `%.2f` | float with 2 decimals | `sprintf("%.2f", 3.14159)` | `3.14` |
| `%5d` | width 5, right aligned | `sprintf("[%5d]", 42)` | `[   42]` |
| `%-8s` | width 8, left aligned | `sprintf("[%-8s]", "ab")` | `[ab      ]` |
| `%05.1f` | zero padded | `sprintf("%05.1f", 2.5)` | `002.5` |
| `%%` | a literal percent sign | `sprintf("%d%%", 50)` | `50%` |

`number_format($number, $decimals, $decimalPoint, $thousandsSeparator)` produces human-friendly amounts:
`number_format(1234567.891, 2)` is `1,234,567.89`, and `number_format(1234.5, 2, ',', '.')` is `1.234,50`
for European formats.

## UTF-8 and the mb_ functions

The classic string functions work on bytes. UTF-8 stores letters such as `é`, `ü`, `ß` or `अ` in two to four
bytes, so byte-based functions can report the wrong length or cut a character in half. The **mbstring**
extension provides character-aware versions:

| Byte function | Character-aware version |
|---|---|
| `strlen` | `mb_strlen` |
| `substr` | `mb_substr` |
| `strtoupper` / `strtolower` | `mb_strtoupper` / `mb_strtolower` |
| `strpos` | `mb_strpos` |
| `str_pad` | `mb_str_pad` (PHP 8.3+) |

Rule of thumb: whenever text comes from users (names, addresses, comments), use the `mb_` functions for
length checks and cutting.
""", code=[
    C("Searching, extracting and replacing", r"""
<?php
declare(strict_types=1);

$file = "  Annual-Report_2026.PDF  ";
$clean = strtolower(trim($file));
echo "Clean name: [$clean]\n";

var_dump(str_ends_with($clean, ".pdf"));
var_dump(strpos($clean, "annual"));
var_dump(strpos($clean, "budget"));

$year = substr($clean, -8, 4);
echo "Year: $year\n";

$slug = str_replace(["_", "."], ["-", "-"], $clean);
echo "Slug: $slug\n";
echo "Hyphens: " . substr_count($slug, "-") . "\n";

$title = ucwords(str_replace("-", " ", substr($clean, 0, 13)));
echo "Title: $title\n";
""", r"""
Clean name: [annual-report_2026.pdf]
bool(true)
int(0)
bool(false)
Year: 2026
Slug: annual-report-2026-pdf
Hyphens: 3
Title: Annual Report
""", r"""
- `trim` removes the surrounding spaces, `strtolower` lowers every letter.
- `str_ends_with` confirms the extension.
- `strpos` finds `annual` at position `0`; this is why a check must use `!== false`, because `0` is falsy.
- A missing substring gives `bool(false)`.
- `substr($clean, -8, 4)` starts 8 characters from the end (`2026.pdf`) and takes 4: `2026`.
- `str_replace` with two arrays turns `_` and `.` into `-`.
- `substr_count` counts the three hyphens.
- `substr($clean, 0, 13)` is `annual-report`; replacing `-` with a space and applying `ucwords` gives `Annual Report`.
"""),
    C("Splitting, padding and formatting a price list", r"""
<?php
declare(strict_types=1);

$csvLine = "Keyboard:29.9,Mouse:12.5,Monitor:189,USB cable:4.75";
$total = 0.0;

printf("%-12s %10s\n", "Item", "Price");
echo str_repeat("-", 23), "\n";
foreach (explode(",", $csvLine) as $entry) {
    [$name, $price] = explode(":", $entry);
    $total += (float) $price;
    printf("%-12s %10s\n", $name, number_format((float) $price, 2));
}
echo str_repeat("-", 23), "\n";
printf("%-12s %10s\n", "Total", number_format($total, 2));
echo sprintf("Average: %.3f", $total / 4), "\n";
echo "European: " . number_format(1234.5, 2, ',', '.') . "\n";
echo "Discount: " . sprintf("%d%%", 15) . "\n";
echo "[" . str_pad("7", 3, "0", STR_PAD_LEFT) . "] [" . str_pad("ok", 6, "*", STR_PAD_BOTH) . "]\n";
""", r"""
Item              Price
-----------------------
Keyboard          29.90
Mouse             12.50
Monitor          189.00
USB cable          4.75
-----------------------
Total            236.15
Average: 59.038
European: 1.234,50
Discount: 15%
[007] [**ok**]
""", r"""
- `printf("%-12s %10s\n", ...)` prints a 12-character left-aligned column, a space and a 10-character right-aligned column.
- `explode(",")` splits the line into four entries, and `explode(":")` splits each into name and price, unpacked with `[$name, $price] = ...`.
- `(float) $price` converts the text to a number so it can be added and formatted.
- `number_format(..., 2)` always shows two decimals; the total of 29.9 + 12.5 + 189 + 4.75 is 236.15.
- `%.3f` rounds 59.0375 to three decimals.
- `number_format(1234.5, 2, ',', '.')` swaps the separators for a European format.
- `%%` prints a literal percent sign; `str_pad` pads on the left with zeros and on both sides with stars.
"""),
    C("UTF-8 text with mb functions", r"""
<?php
declare(strict_types=1);

$name = "Zoë Müller";
echo "strlen:    " . strlen($name) . "\n";
echo "mb_strlen: " . mb_strlen($name) . "\n";
echo "mb_substr: " . mb_substr($name, 0, 3) . "\n";
echo "upper:     " . mb_strtoupper($name) . "\n";
echo "initials:  " . mb_substr($name, 0, 1) . mb_substr($name, mb_strpos($name, " ") + 1, 1) . "\n";
""", r"""
strlen:    12
mb_strlen: 10
mb_substr: Zoë
upper:     ZOË MÜLLER
initials:  ZM
""", r"""
- `ë` and `ü` each take two bytes in UTF-8, so `strlen` reports 12 bytes for 10 visible characters.
- `mb_strlen` counts characters: 10.
- `mb_substr($name, 0, 3)` keeps the complete `ë`; `substr` with byte offsets could cut it in half.
- `mb_strtoupper` upper-cases accented letters too.
- `mb_strpos` finds the space at character position 3, so the second initial is the character after it.
"""),
], after=r"""
## Common mistakes

- **Testing `strpos` with `if (strpos(...))`.** A match at position 0 is treated as false. Use `!== false` or `str_contains`.
- **Mixing up argument order.** Most search functions are `(haystack, needle)`, but `explode` and `implode` take the separator first.
- **Formatting money with `round` and concatenation.** `round(5.5, 2)` prints `5.5`, not `5.50`; use `number_format` or `%.2f`.
- **Using byte functions on names and addresses.** Use `mb_strlen`/`mb_substr` for user text.
- **Forgetting that string functions return a new value.** `trim($s);` alone does nothing; assign the result: `$s = trim($s);`.

## Key points

- `str_contains`, `str_starts_with`, `str_ends_with` give clear yes/no checks.
- `explode`/`implode` convert between text and arrays.
- `printf`/`sprintf` and `str_pad` produce aligned, readable reports; `number_format` formats amounts.
- `mb_` functions count and cut characters instead of bytes.
""", links=links("string_funcs", "sprintf", "mbstring"))

L3 = L("Regular Expressions with preg Functions", 60, r"""
## Learning objectives

By the end of this lesson you will be able to:

- read and write simple regular expression patterns,
- test input with `preg_match` and capture parts of a match,
- find every match with `preg_match_all`,
- transform text with `preg_replace` and `preg_replace_callback`,
- split text on flexible separators with `preg_split`.

## Why regular expressions

String functions such as `str_contains` search for one fixed piece of text. A **regular expression** (regex)
describes a *pattern*: "four digits, a dash, two digits", "a word that starts with a capital letter",
"one or more spaces or commas". PHP uses the PCRE library through functions that start with `preg_`.

A pattern is written as a string between **delimiters**, usually slashes, optionally followed by
**modifiers**:

```php
'/^[A-Z]{3}-\d{3}$/'    // e.g. PHP-101
'/colou?r/i'            // color or colour, any case (modifier i)
```

Use single quotes for patterns so PHP does not interpret backslashes before PCRE sees them.

## The building blocks

| Pattern | Matches |
|---|---|
| `abc` | the literal text abc |
| `.` | any single character except newline |
| `\d`, `\w`, `\s` | a digit, a word character (letter, digit, `_`), whitespace |
| `\D`, `\W`, `\S` | the opposite of the above |
| `[aeiou]` | one of the listed characters |
| `[^0-9]` | any character that is not a digit |
| `^` and `$` | start and end of the string |
| `\b` | a word boundary |
| `(...)` | a capturing group |
| `(?<name>...)` | a named group |
| `a`&#124;`b` | a or b (alternation) |

## Quantifiers

| Quantifier | Meaning |
|---|---|
| `*` | 0 or more |
| `+` | 1 or more |
| `?` | 0 or 1 (optional) |
| `{3}` | exactly 3 |
| `{2,5}` | between 2 and 5 |
| `{2,}` | 2 or more |

Quantifiers are **greedy**: they take as much as possible. Adding `?` (`.*?`) makes them lazy, so they take
as little as possible. For example, on `<b>one</b><b>two</b>` the pattern `/<b>.*<\/b>/` matches the whole
text, while `/<b>.*?<\/b>/` matches only `<b>one</b>`.

## Common modifiers

| Modifier | Effect |
|---|---|
| `i` | case-insensitive |
| `m` | `^` and `$` match at every line |
| `u` | treat pattern and subject as UTF-8 |
| `x` | ignore whitespace in the pattern (for readable, commented patterns) |

## preg_match: test and capture

`preg_match($pattern, $subject, $matches)` returns `1` if the pattern matches, `0` if not (and `false` on
an invalid pattern). The optional third argument receives the matched text: index 0 is the whole match, then
one entry per group. Named groups appear under their name as well as their number.

## preg_match_all: every match

`preg_match_all` finds all non-overlapping matches. With the default flag, `$matches[0]` is the list of
complete matches and `$matches[1]` the list of first groups. It returns the number of matches.

## preg_replace and preg_replace_callback

`preg_replace($pattern, $replacement, $subject)` replaces every match. In the replacement, `$1` refers to
the first group. When the new text must be computed, `preg_replace_callback` calls a function for every
match and uses its return value.

## preg_split

`preg_split('/[\s,;]+/', $text, -1, PREG_SPLIT_NO_EMPTY)` splits on any run of spaces, commas or
semicolons and drops empty pieces. This is more forgiving than `explode` for user-typed lists.

## When not to use a regex

Regexes are powerful but easy to get wrong. For emails, URLs and numbers, `filter_var` (module 7) is
clearer and better tested. For simple fixed text, `str_contains` and `str_replace` are faster and easier to
read. Never try to parse HTML with a regex; use a parser such as `DOMDocument`.
""", code=[
    C("Validating codes and capturing parts", r"""
<?php
declare(strict_types=1);

$codes = ["PHP-101", "php-101", "JAVA-2", "SQL-310"];
foreach ($codes as $code) {
    $ok = preg_match('/^[A-Z]{3,4}-\d{3}$/', $code);
    echo str_pad($code, 8) . ($ok === 1 ? "valid" : "invalid") . "\n";
}

$date = "Invoice date: 2026-12-14";
if (preg_match('/(?<year>\d{4})-(?<month>\d{2})-(?<day>\d{2})/', $date, $m)) {
    echo "Full match: {$m[0]}\n";
    echo "Day {$m['day']}, month {$m['month']}, year {$m['year']}\n";
}
""", r"""
PHP-101 valid
php-101 invalid
JAVA-2  invalid
SQL-310 valid
Full match: 2026-12-14
Day 14, month 12, year 2026
""", r"""
- `^[A-Z]{3,4}-\d{3}$` means: from the start, 3 or 4 capital letters, a dash, exactly 3 digits, then the end.
- `php-101` fails because the class `[A-Z]` is case-sensitive (no `i` modifier); `JAVA-2` has only one digit.
- `str_pad($code, 8)` aligns the results.
- The second pattern uses named groups; `$m[0]` holds the whole match and `$m['day']` etc. the named parts.
"""),
    C("Finding, replacing and splitting", r"""
<?php
declare(strict_types=1);

$text = "Call 555-0142 or 555-0199. Office: 555-0100.";
$count = preg_match_all('/\d{3}-(\d{4})/', $text, $m);
echo "Found $count numbers: " . implode(", ", $m[0]) . "\n";
echo "Extensions: " . implode(", ", $m[1]) . "\n";

echo preg_replace('/\d{3}-(\d{4})/', 'XXX-$1', $text), "\n";

$tags = preg_split('/[\s,;]+/', " php, web;;backend   api ", -1, PREG_SPLIT_NO_EMPTY);
print_r($tags);

$title = preg_replace_callback('/\b[a-z]/', fn(array $x): string => strtoupper($x[0]), "the art of clean code");
echo $title, "\n";

$spaces = preg_replace('/\s+/', ' ', "too    many\t\tspaces");
echo $spaces, "\n";
""", r"""
Found 3 numbers: 555-0142, 555-0199, 555-0100
Extensions: 0142, 0199, 0100
Call XXX-0142 or XXX-0199. Office: XXX-0100.
Array
(
    [0] => php
    [1] => web
    [2] => backend
    [3] => api
)
The Art Of Clean Code
too many spaces
""", r"""
- `preg_match_all` returns 3; `$m[0]` holds the full matches and `$m[1]` the captured last four digits.
- `preg_replace` keeps the group with `$1` and masks the prefix.
- `preg_split` splits on any run of whitespace, commas and semicolons; `PREG_SPLIT_NO_EMPTY` removes the empty pieces at the start and end.
- `preg_replace_callback` upper-cases each lower-case letter that follows a word boundary; the arrow function receives the match array.
- `\s+` collapses spaces and tabs into a single space.
"""),
], after=r"""
## Common mistakes

- **Forgetting the delimiters.** `preg_match('^\d+$', $s)` raises a warning; write `'/^\d+$/'`.
- **Forgetting the anchors.** `/\d{3}/` also matches inside `"abc12345"`. Use `^...$` to validate a whole value.
- **Using double quotes for patterns.** `"\d"` happens to survive, but double quotes turn sequences such as `\$`, `\n` or `\\` into other characters before PCRE sees the pattern. Single quotes pass backslashes through unchanged.
- **Checking `if (preg_match(...) == false)`.** `0` (no match) and `false` (error) are different; compare with `=== 1`.
- **Forgetting `u` for UTF-8.** Without it, `.` matches one byte, not one character.

## Key points

- Patterns are strings with delimiters and optional modifiers.
- `preg_match` tests and captures, `preg_match_all` finds all, `preg_replace` transforms, `preg_split` splits.
- Anchor validation patterns and keep them simple; use `filter_var` for standard formats.
""", links=links("preg_match", "pcre_syntax"))

PRACTICE = L("Practice: Strings and Regular Expressions", 75, r"""
## Learning objectives

- Apply string functions to clean, format and analyse real text.
- Use regular expressions to validate and extract data.
- Find and fix typical string bugs.

Work through the exercises in order. Try each one before you read the solution. All solutions are complete
programs you can run with `php main.php`.

## Exercise 1 (beginner): Name badge

Given `$first = "  aNIta "` and `$last = "sharma"`, print a badge line `| Anita SHARMA |` where the first
name is trimmed and capitalised (only the first letter upper case) and the last name upper case. Then print
the number of characters in the full name `Anita SHARMA`.

## Exercise 2 (intermediate): Word statistics

For the sentence `"The quick brown fox jumps over the lazy dog the end"`, count how often each word occurs
(case-insensitive) and print the words that appear more than once, then the longest word.

Hint: `strtolower`, `explode`, `array_count_values`, and a loop that tracks the longest word with `strlen`.

## Exercise 3 (advanced): Log line parser

Each log line looks like `2026-12-14 09:15:02 [ERROR] Disk full on /dev/sda1`. Write a function that uses a
regex with named groups to return an array with `date`, `time`, `level` and `message`, or `null` if the line
does not match. Then print a count per level for a list of lines.

## Exercise 4 (debugging): The search that never finds the first word

This program should report that "Error" appears in the message, but it prints "not found". Find the bug.

```php
<?php
$message = "Error: connection refused";
if (strpos($message, "Error")) {
    echo "found\n";
} else {
    echo "not found\n";
}
```

**What is wrong:** `strpos` returns `0` because the word is at the very beginning. `0` is converted to
`false` in the `if`. Fix it with `strpos($message, "Error") !== false` or, better, `str_contains($message, "Error")`.

## Exercise 5 (real-world scenario): Clean product codes from a spreadsheet

A shop exported product codes typed by different people: `" ab-12 "`, `"AB_0034"`, `"ab12"`, `"XY-7"`,
`"bad code"`. The official format is two capital letters, a dash and four digits (`AB-0012`). Normalise each
code (trim, upper case, `_` to `-`, insert the dash if missing, left-pad the number with zeros) and report
codes that still do not fit the format.
""", code=[
    C("Solution 1: Name badge", r"""
<?php
declare(strict_types=1);

$first = "  aNIta ";
$last = "sharma";

$cleanFirst = ucfirst(strtolower(trim($first)));
$cleanLast = strtoupper($last);
$full = "$cleanFirst $cleanLast";

echo "| $full |\n";
echo "Characters: " . strlen($full) . "\n";
""", r"""
| Anita SHARMA |
Characters: 12
""", r"""
- `trim` removes the spaces, `strtolower` normalises `aNIta` to `anita`, and `ucfirst` capitalises only the first letter.
- The full name has 5 + 1 + 6 = 12 characters (all plain ASCII, so `strlen` is fine here).
"""),
    C("Solution 2: Word statistics", r"""
<?php
declare(strict_types=1);

$sentence = "The quick brown fox jumps over the lazy dog the end";
$words = explode(" ", strtolower($sentence));
$counts = array_count_values($words);

foreach ($counts as $word => $n) {
    if ($n > 1) {
        echo "$word: $n\n";
    }
}

$longest = "";
foreach ($words as $word) {
    if (strlen($word) > strlen($longest)) {
        $longest = $word;
    }
}
echo "Longest word: $longest (" . strlen($longest) . " letters)\n";
""", r"""
the: 3
Longest word: quick (5 letters)
""", r"""
- Lower-casing first makes `The` and `the` the same word.
- `array_count_values` returns word => count; only `the` occurs more than once.
- The loop keeps the first word of the greatest length: `quick`, `brown` and `jumps` all have 5 letters, and `quick` comes first because the comparison is strictly greater.
"""),
    C("Solution 3: Log line parser", r"""
<?php
declare(strict_types=1);

function parseLogLine(string $line): ?array
{
    $pattern = '/^(?<date>\d{4}-\d{2}-\d{2}) (?<time>\d{2}:\d{2}:\d{2}) \[(?<level>[A-Z]+)\] (?<message>.+)$/';
    if (preg_match($pattern, $line, $m) !== 1) {
        return null;
    }
    return ["date" => $m['date'], "time" => $m['time'], "level" => $m['level'], "message" => $m['message']];
}

$lines = [
    "2026-12-14 09:15:02 [ERROR] Disk full on /dev/sda1",
    "2026-12-14 09:16:10 [INFO] Backup started",
    "garbage line",
    "2026-12-14 09:20:45 [ERROR] Backup failed",
    "2026-12-14 09:21:00 [WARN] Retrying in 60 seconds",
];

$perLevel = [];
foreach ($lines as $line) {
    $entry = parseLogLine($line);
    if ($entry === null) {
        echo "Skipped: $line\n";
        continue;
    }
    $perLevel[$entry['level']] = ($perLevel[$entry['level']] ?? 0) + 1;
}
ksort($perLevel);
foreach ($perLevel as $level => $n) {
    printf("%-6s %d\n", $level, $n);
}
$first = parseLogLine($lines[0]);
echo "First message: {$first['message']} at {$first['time']}\n";
""", r"""
Skipped: garbage line
ERROR  2
INFO   1
WARN   1
First message: Disk full on /dev/sda1 at 09:15:02
""", r"""
- The named groups make the result readable; `\[` and `\]` escape the brackets because `[` starts a character class in a regex.
- The function returns `null` (type `?array`) when the line does not match.
- `$perLevel[...] ?? 0` starts each counter at zero; `ksort` orders the levels alphabetically.
"""),
    C("Solution 5: Clean product codes", r"""
<?php
declare(strict_types=1);

function normaliseCode(string $raw): ?string
{
    $code = strtoupper(str_replace("_", "-", trim($raw)));
    if (preg_match('/^([A-Z]{2})-?(\d{1,4})$/', $code, $m) !== 1) {
        return null;
    }
    return $m[1] . "-" . str_pad($m[2], 4, "0", STR_PAD_LEFT);
}

$raw = [" ab-12 ", "AB_0034", "ab12", "XY-7", "bad code"];
foreach ($raw as $value) {
    $code = normaliseCode($value);
    printf("%-10s => %s\n", "'" . $value . "'", $code ?? "REJECTED");
}
""", r"""
' ab-12 '  => AB-0012
'AB_0034'  => AB-0034
'ab12'     => AB-0012
'XY-7'     => XY-0007
'bad code' => REJECTED
""", r"""
- Trimming, upper-casing and replacing `_` first means the regex only has to handle one shape.
- `-?` makes the dash optional, so `AB12` is accepted; the digits are captured separately and padded to four with `str_pad`.
- Anything else (such as `BAD CODE`) does not match and is reported as `REJECTED` through the null-coalescing operator `??`.
"""),
])

QUIZ = L("Quiz: Strings and Regular Expressions", 25, r"""
## Learning objectives

- Check your understanding of quoting, interpolation, string functions and regular expressions.

Answer every question before opening the answer key at the end.
""", quiz=[
    Q("output", "What does this program print?", "`Hi $name!`", "Single quotes do not interpolate, so `$name` is printed literally.",
      code="<?php\n$name = 'Lee';\necho 'Hi $name!';"),
    Q("mcq", "Which expression correctly checks whether `$s` contains `\"abc\"` anywhere, including at position 0?",
      1, "`strpos` can return 0, which is falsy; `!== false` distinguishes 0 from no match. `str_contains` would also work.",
      options=["`if (strpos($s, 'abc'))`", "`if (strpos($s, 'abc') !== false)`", "`if (strpos($s, 'abc') == true)`", "`if (strpos('abc', $s) !== false)`"]),
    Q("fill", "Complete the call so it prints `0042`: `echo str_pad('42', 4, '0', ____);`", "`STR_PAD_LEFT`",
      "Padding on the left puts the zeros before the digits."),
    Q("truefalse", "`strlen('café')` returns 4 when the file is saved as UTF-8.", False,
      "`é` uses two bytes in UTF-8, so `strlen` returns 5. `mb_strlen` returns 4."),
    Q("multi", "Which of these strings interpolate the variable `$user`?", [0, 2],
      "Double quotes and heredocs interpolate; single quotes and nowdocs do not.",
      options=['`"Hello $user"`', "`'Hello $user'`", "A heredoc `<<<EOT ... $user ... EOT`", "A nowdoc `<<<'EOT' ... $user ... EOT`"]),
    Q("output", "What does this print?", "`a-b-c`", "`explode` splits on commas into three elements and `implode` joins them with dashes.",
      code="<?php\necho implode('-', explode(',', 'a,b,c'));"),
    Q("output", "What does this print?", "`  7.50|` (two spaces, then 7.50 and a bar)", "`%6.2f` formats 7.5 with two decimals (`7.50`, four characters) and pads it to a width of 6 on the left.",
      code="<?php\nprintf(\"%6.2f|\", 7.5);"),
    Q("debug", "This line is a parse error. Why, and how do you fix it?", "Array elements with quoted keys inside a double-quoted string need braces: `echo \"Name: {$row['name']}\";`",
      "Without braces PHP cannot parse `$row['name']` inside the string. Braces mark the full expression.",
      code="<?php\n$row = ['name' => 'Ana'];\necho \"Name: $row['name']\";"),
    Q("mcq", "Which pattern matches a whole string of exactly five digits?", 2,
      "Anchors `^` and `$` force the whole string to match, and `\\d{5}` means exactly five digits.",
      options=["`/\\d{5}/`", "`/^\\d+$/`", "`/^\\d{5}$/`", "`/[0-9]{1,5}/`"]),
    Q("short", "What is the difference between `preg_match` and `preg_match_all`?",
      "`preg_match` stops after the first match and returns 0 or 1; `preg_match_all` finds every non-overlapping match and returns how many it found.",
      "Use `preg_match` to validate or extract one value and `preg_match_all` to collect all occurrences."),
])

ASSIGN = L("Assignment: Contact List Cleaner", 90, r"""
## Learning objectives

- Combine string functions, formatting and regular expressions in one realistic program.

This assignment brings the module together. Read the brief, write your own solution, then compare it with
the reference solution.
""", assignment=A(
    "Contact list cleaner and report",
    r"""
A club exported its member list as text: one member per line in the form `name;email;phone`. The data is
messy: extra spaces, inconsistent capitalisation, phone numbers with spaces, dots or brackets, and some
invalid emails. Write a program that cleans every line and prints an aligned report with a summary.
""",
    [
        "Store the raw data in a heredoc inside the program (at least 6 lines, including at least one invalid email and one blank line).",
        "Skip blank lines. Split each line with `explode(';', ...)` and trim every field.",
        "Format the name in title case (`ucwords(strtolower(...))`).",
        "Lower-case the email and validate it with a regular expression; mark invalid ones.",
        "Keep only the digits of the phone number and format 10-digit numbers as `XXX-XXX-XXXX`; otherwise show `n/a`.",
        "Print an aligned table with `printf` (name, email, phone, status) and a summary line with valid and invalid counts.",
    ],
    [("Correct parsing and trimming of all fields", 20), ("Name and email normalisation", 15),
     ("Regular expression validation of emails", 20), ("Phone number cleaning and formatting", 20),
     ("Aligned, readable output with printf", 15), ("Code quality: functions, naming, strict types", 10)],
    ["`preg_replace('/\\D+/', '', $phone)` keeps only digits.", "`substr` splits the 10 digits into 3, 3 and 4.",
     "A simple email pattern is `/^[a-z0-9._%+-]+@[a-z0-9.-]+\\.[a-z]{2,}$/`."],
    C("Contact report", r"""
<?php
declare(strict_types=1);

const EMAIL_PATTERN = '/^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$/';

function cleanName(string $name): string
{
    return ucwords(strtolower(trim($name)));
}

function cleanPhone(string $phone): string
{
    $digits = preg_replace('/\D+/', '', $phone);
    if (strlen($digits) !== 10) {
        return "n/a";
    }
    return substr($digits, 0, 3) . "-" . substr($digits, 3, 3) . "-" . substr($digits, 6);
}

$raw = <<<DATA
  priya NAIR ; Priya.Nair@Example.com ; 555 123 4567
JOHN smith;john.smith@example;555-987-6543

maria garcia ;maria@example.org; (555) 222-3333
  lee wong;LEE.WONG@EXAMPLE.NET;12345
omar ali; omar@@example.com ;555.444.1111
DATA;

$valid = 0;
$invalid = 0;
printf("%-14s %-26s %-13s %s\n", "Name", "Email", "Phone", "Status");
echo str_repeat("=", 62), "\n";
foreach (explode("\n", $raw) as $line) {
    if (trim($line) === "") {
        continue;
    }
    [$name, $email, $phone] = array_map('trim', explode(";", $line));
    $email = strtolower($email);
    $ok = preg_match(EMAIL_PATTERN, $email) === 1;
    $ok ? $valid++ : $invalid++;
    printf("%-14s %-26s %-13s %s\n", cleanName($name), $email, cleanPhone($phone), $ok ? "OK" : "INVALID EMAIL");
}
echo str_repeat("=", 62), "\n";
echo "Valid: $valid, invalid: $invalid\n";
""", r"""
Name           Email                      Phone         Status
==============================================================
Priya Nair     priya.nair@example.com     555-123-4567  OK
John Smith     john.smith@example         555-987-6543  INVALID EMAIL
Maria Garcia   maria@example.org          555-222-3333  OK
Lee Wong       lee.wong@example.net       n/a           OK
Omar Ali       omar@@example.com          555-444-1111  INVALID EMAIL
==============================================================
Valid: 3, invalid: 2
""", r"""
- The heredoc holds the raw data including a blank line, which is skipped with `trim($line) === ""`.
- `array_map('trim', explode(";", $line))` trims every field at once; the three values are unpacked into variables.
- `cleanName` normalises case, `cleanPhone` strips every non-digit with `\D+` and formats only 10-digit numbers.
- The email pattern requires a dot and at least two letters after the domain name, so `john.smith@example` and the double `@` fail.
- The ternary `$ok ? $valid++ : $invalid++` updates the right counter; `printf` widths keep the columns aligned.
"""),
))

MODULE = MOD(
    "Strings and Regular Expressions",
    "Quoting and interpolation, the most important string functions, formatted output, UTF-8 text with mbstring, and pattern matching with PCRE regular expressions.",
    [L1, L2, L3], PRACTICE, QUIZ, ASSIGN,
    concepts_title="Working with text",
    concepts_desc="String literals, string functions, formatting, UTF-8 and regular expressions.",
)
