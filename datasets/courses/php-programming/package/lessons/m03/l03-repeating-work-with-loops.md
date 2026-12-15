## Learning objectives

By the end of this lesson you will be able to:

- repeat code with `while`, `do ... while`, `for` and `foreach`,
- choose the right loop for a task,
- control loops with `break` and `continue`,
- write nested loops and avoid infinite and off-by-one loops.

## Why loops

A loop repeats a block of statements. Without loops, processing 1000 orders would need 1000 copies of the same
code. Every loop has three parts, even when they are not all written in one place: a **start state**, a
**condition** that decides whether to run again, and a **step** that moves towards the end.

## while

```php
while (condition) {
    // body
}
```

The condition is checked **before** each pass. If it is false at the start, the body never runs. Use `while`
when you do not know in advance how many passes you need: "keep doubling until it exceeds 2000", "read until the
file ends".

## do ... while

```php
do {
    // body
} while (condition);
```

The condition is checked **after** each pass, so the body runs **at least once**. It suits "do something, then
decide whether to repeat", such as showing a menu once and repeating it while the user does not choose Exit. Note
the semicolon after the closing `while (...)`.

## for

```php
for (start; condition; step) {
    // body
}
```

`for` keeps the three loop parts on one line, which makes counting loops easy to read:
`for ($i = 1; $i <= 10; $i++)`. The step can be anything: `$i += 2`, `$i--`, `$i *= 2`.

## foreach

`foreach` walks over every element of an array (Module 5 covers arrays fully):

```php
foreach ($prices as $price) { ... }          // values only
foreach ($prices as $item => $price) { ... } // keys and values
```

It needs no counter and cannot run past the end, so it is the safest and most common loop in PHP for
collections.

| Loop | Use when |
|---|---|
| `foreach` | processing each element of an array |
| `for` | counting a known number of steps |
| `while` | repeating until a condition changes, count unknown |
| `do ... while` | the body must run at least once |

## break and continue

- `break` leaves the loop immediately (for example when the item you searched for is found).
- `continue` skips the rest of the current pass and starts the next one (for example to skip invalid data).

In nested loops both apply to the innermost loop; `break 2` leaves two levels at once.

## Nested loops

A loop inside a loop runs the inner loop completely for every pass of the outer one. A 4 x 4 table needs
4 x 4 = 16 inner passes. Nested loops are natural for grids, tables and comparing every item with every other
item, but the work grows quickly: 1000 items compared with 1000 items is a million passes.

## Infinite loops and off-by-one errors

An **infinite loop** never reaches a false condition, usually because the step is missing or skipped (a
`continue` before the increment is a classic). On the command line stop it with `Ctrl+C`; on a web server PHP
stops the script after `max_execution_time` (30 seconds by default).

An **off-by-one error** runs one pass too many or too few: `<` versus `<=`, starting at 0 versus 1. When you
write a loop, check the first and the last pass by hand.

#### Example: while and do-while

```php
<?php
declare(strict_types=1);

$balance = 1000.0;
$years = 0;
while ($balance < 2000) {
    $balance *= 1.08;
    $years++;
}
echo "Doubled after $years years: ", number_format($balance, 2), "\n";

$attempt = 0;
do {
    $attempt++;
    echo "Attempt $attempt\n";
} while ($attempt < 3);

$n = 10;
do {
    echo "Runs once even though $n is not below 5\n";
} while ($n < 5);

$count = 0;
while ($count > 0) {
    echo "This line never prints\n";
}
echo "Done\n";
```

Expected output:

```text
Doubled after 10 years: 2,158.92
Attempt 1
Attempt 2
Attempt 3
Runs once even though 10 is not below 5
Done
```

- The `while` loop does not know in advance how many years are needed. Each pass grows the balance by 8% and
  counts a year; after 9 years the balance is 1999.00, after 10 it is 2158.92, so the loop stops.
- `number_format` adds a thousands separator by default, so the value prints as `2,158.92`.
- The first `do ... while` runs three times: the check `$attempt < 3` happens after each pass.
- The second `do ... while` shows the key difference: the body runs once although the condition is false.
- The final `while` starts with a false condition, so its body never runs.

#### Example: for loops and a nested table

```php
<?php
declare(strict_types=1);

for ($i = 10; $i > 0; $i -= 3) {
    echo $i, " ";
}
echo "\n";

for ($i = 1; $i <= 4; $i++) {
    for ($j = 1; $j <= 4; $j++) {
        printf("%4d", $i * $j);
    }
    echo "\n";
}

for ($row = 1; $row <= 4; $row++) {
    echo str_repeat("*", $row), "\n";
}
```

Expected output:

```text
10 7 4 1
   1   2   3   4
   2   4   6   8
   3   6   9  12
   4   8  12  16
*
**
***
****
```

- The first `for` counts down in steps of 3: 10, 7, 4, 1; the next value, -2, fails `$i > 0`.
- In the table, the outer loop chooses the row and the inner loop prints four columns for it. `printf("%4d", ...)`
  prints a number right-aligned in four characters, so the columns line up.
- After the inner loop finishes, `echo "\n"` ends the row.
- `str_repeat("*", $row)` builds a string of `$row` stars, giving a growing triangle.

#### Example: foreach with break and continue

```php
<?php
declare(strict_types=1);

$temperatures = ["Mon" => 31, "Tue" => 35, "Wed" => -999, "Thu" => 29, "Fri" => 38, "Sat" => 41, "Sun" => 30];

$sum = 0;
$count = 0;
foreach ($temperatures as $day => $t) {
    if ($t === -999) {
        echo "$day: sensor error, skipped\n";
        continue;
    }
    if ($t >= 40) {
        echo "$day: heat alert at $t, stopping\n";
        break;
    }
    $sum += $t;
    $count++;
}
echo "Days averaged: $count\n";
echo "Average: ", round($sum / $count, 1), "\n";
```

Expected output:

```text
Wed: sensor error, skipped
Sat: heat alert at 41, stopping
Days averaged: 4
Average: 33.3
```

- The array maps each day (key) to a temperature (value); `foreach ($temperatures as $day => $t)` gives both.
- `-999` marks a broken reading: `continue` skips the rest of that pass, so Wednesday is not added.
- On Saturday the temperature reaches 41 and `break` ends the whole loop; Sunday is never processed.
- Mon, Tue, Thu and Fri were added: 31 + 35 + 29 + 38 = 133 over 4 days = 33.25, rounded to one decimal 33.3.

## Common mistakes

- **Forgetting the step** in a `while` loop, or skipping it with `continue`: the loop never ends.
- **Using `<=` with a zero-based count** (`for ($i = 0; $i <= $n; $i++)` runs `$n + 1` times).
- **Changing the loop counter inside a `for` body.** It makes the number of passes hard to predict.
- **Missing semicolon after `do { } while (...)`.**
- **Doing expensive work in the condition**, such as `for ($i = 0; $i < count($big); $i++)`; compute it once
  before the loop.

## Key points

- `while` checks first, `do ... while` checks after the first pass, `for` counts, `foreach` walks arrays.
- `break` leaves a loop, `continue` skips to the next pass.
- Check the first and last pass of every loop to avoid off-by-one errors.
