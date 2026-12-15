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

#### Example: Searching, extracting and replacing

```php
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
```

Expected output:

```text
Clean name: [annual-report_2026.pdf]
bool(true)
int(0)
bool(false)
Year: 2026
Slug: annual-report-2026-pdf
Hyphens: 3
Title: Annual Report
```

- `trim` removes the surrounding spaces, `strtolower` lowers every letter.
- `str_ends_with` confirms the extension.
- `strpos` finds `annual` at position `0`; this is why a check must use `!== false`, because `0` is falsy.
- A missing substring gives `bool(false)`.
- `substr($clean, -8, 4)` starts 8 characters from the end (`2026.pdf`) and takes 4: `2026`.
- `str_replace` with two arrays turns `_` and `.` into `-`.
- `substr_count` counts the three hyphens.
- `substr($clean, 0, 13)` is `annual-report`; replacing `-` with a space and applying `ucwords` gives `Annual Report`.

#### Example: Splitting, padding and formatting a price list

```php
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
```

Expected output:

```text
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
```

- `printf("%-12s %10s\n", ...)` prints a 12-character left-aligned column, a space and a 10-character right-aligned column.
- `explode(",")` splits the line into four entries, and `explode(":")` splits each into name and price, unpacked with `[$name, $price] = ...`.
- `(float) $price` converts the text to a number so it can be added and formatted.
- `number_format(..., 2)` always shows two decimals; the total of 29.9 + 12.5 + 189 + 4.75 is 236.15.
- `%.3f` rounds 59.0375 to three decimals.
- `number_format(1234.5, 2, ',', '.')` swaps the separators for a European format.
- `%%` prints a literal percent sign; `str_pad` pads on the left with zeros and on both sides with stars.

#### Example: UTF-8 text with mb functions

```php
<?php
declare(strict_types=1);

$name = "Zoë Müller";
echo "strlen:    " . strlen($name) . "\n";
echo "mb_strlen: " . mb_strlen($name) . "\n";
echo "mb_substr: " . mb_substr($name, 0, 3) . "\n";
echo "upper:     " . mb_strtoupper($name) . "\n";
echo "initials:  " . mb_substr($name, 0, 1) . mb_substr($name, mb_strpos($name, " ") + 1, 1) . "\n";
```

Expected output:

```text
strlen:    12
mb_strlen: 10
mb_substr: Zoë
upper:     ZOË MÜLLER
initials:  ZM
```

- `ë` and `ü` each take two bytes in UTF-8, so `strlen` reports 12 bytes for 10 visible characters.
- `mb_strlen` counts characters: 10.
- `mb_substr($name, 0, 3)` keeps the complete `ë`; `substr` with byte offsets could cut it in half.
- `mb_strtoupper` upper-cases accented letters too.
- `mb_strpos` finds the space at character position 3, so the second initial is the character after it.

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
