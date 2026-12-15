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

#### Example: Validating codes and capturing parts

```php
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
```

Expected output:

```text
PHP-101 valid
php-101 invalid
JAVA-2  invalid
SQL-310 valid
Full match: 2026-12-14
Day 14, month 12, year 2026
```

- `^[A-Z]{3,4}-\d{3}$` means: from the start, 3 or 4 capital letters, a dash, exactly 3 digits, then the end.
- `php-101` fails because the class `[A-Z]` is case-sensitive (no `i` modifier); `JAVA-2` has only one digit.
- `str_pad($code, 8)` aligns the results.
- The second pattern uses named groups; `$m[0]` holds the whole match and `$m['day']` etc. the named parts.

#### Example: Finding, replacing and splitting

```php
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
```

Expected output:

```text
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
```

- `preg_match_all` returns 3; `$m[0]` holds the full matches and `$m[1]` the captured last four digits.
- `preg_replace` keeps the group with `$1` and masks the prefix.
- `preg_split` splits on any run of whitespace, commas and semicolons; `PREG_SPLIT_NO_EMPTY` removes the empty pieces at the start and end.
- `preg_replace_callback` upper-cases each lower-case letter that follows a word boundary; the arrow function receives the match array.
- `\s+` collapses spaces and tabs into a single space.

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
