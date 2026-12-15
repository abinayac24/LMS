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

#### Example: Solution 1: Name badge

```php
<?php
declare(strict_types=1);

$first = "  aNIta ";
$last = "sharma";

$cleanFirst = ucfirst(strtolower(trim($first)));
$cleanLast = strtoupper($last);
$full = "$cleanFirst $cleanLast";

echo "| $full |\n";
echo "Characters: " . strlen($full) . "\n";
```

Expected output:

```text
| Anita SHARMA |
Characters: 12
```

- `trim` removes the spaces, `strtolower` normalises `aNIta` to `anita`, and `ucfirst` capitalises only the first letter.
- The full name has 5 + 1 + 6 = 12 characters (all plain ASCII, so `strlen` is fine here).

#### Example: Solution 2: Word statistics

```php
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
```

Expected output:

```text
the: 3
Longest word: quick (5 letters)
```

- Lower-casing first makes `The` and `the` the same word.
- `array_count_values` returns word => count; only `the` occurs more than once.
- The loop keeps the first word of the greatest length: `quick`, `brown` and `jumps` all have 5 letters, and `quick` comes first because the comparison is strictly greater.

#### Example: Solution 3: Log line parser

```php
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
```

Expected output:

```text
Skipped: garbage line
ERROR  2
INFO   1
WARN   1
First message: Disk full on /dev/sda1 at 09:15:02
```

- The named groups make the result readable; `\[` and `\]` escape the brackets because `[` starts a character class in a regex.
- The function returns `null` (type `?array`) when the line does not match.
- `$perLevel[...] ?? 0` starts each counter at zero; `ksort` orders the levels alphabetically.

#### Example: Solution 5: Clean product codes

```php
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
```

Expected output:

```text
' ab-12 '  => AB-0012
'AB_0034'  => AB-0034
'ab12'     => AB-0012
'XY-7'     => XY-0007
'bad code' => REJECTED
```

- Trimming, upper-casing and replacing `_` first means the regex only has to handle one shape.
- `-?` makes the dash optional, so `AB12` is accepted; the digits are captured separately and padded to four with `str_pad`.
- Anything else (such as `BAD CODE`) does not match and is reported as `REJECTED` through the null-coalescing operator `??`.
