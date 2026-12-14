"""Module 3: Control Flow: Conditions and Loops."""

from h import A, C, L, MOD, Q, links

# ---------------------------------------------------------------------------------------------------------
L1 = L(
    "Making Decisions with if, elseif and else",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- write `if`, `if ... else` and `if ... elseif ... else` statements,
- order conditions correctly when ranges overlap,
- nest decisions and combine conditions with `&&` and `||`,
- use truthiness, `empty()` and `isset()` in conditions,
- recognise the alternative syntax used inside HTML templates.

## The if statement

A program becomes useful when it can react differently to different data. The `if` statement runs a block of
code only when its condition is true:

```php
if ($stock === 0) {
    echo "Sold out\n";
}
```

The condition is any expression; PHP converts its value to a boolean using the truthy/falsy rules from Module 2.
The block in braces `{ }` can contain any number of statements. PHP allows you to drop the braces for a single
statement, but always writing them prevents a classic bug where a second line is added and silently runs
unconditionally.

## else and elseif

`else` gives an alternative when the condition is false. `elseif` (also written `else if`) adds further
conditions that are tested in order; **the first true branch wins and the rest are skipped**:

```php
if ($temperature < 0) {
    $advice = "Freezing: stay inside";
} elseif ($temperature < 15) {
    $advice = "Cold: take a jacket";
} elseif ($temperature < 28) {
    $advice = "Pleasant";
} else {
    $advice = "Hot: drink water";
}
```

Because the first true branch wins, the order of overlapping ranges matters. Testing `$score >= 60` before
`$score >= 90` would give every excellent student a C. Order range checks from the most specific to the most
general, or write each branch with both limits (`$score >= 60 && $score < 75`).

## Nested decisions

An `if` can contain another `if`. Nesting expresses "only check this when that is already true". Two levels are
fine; deeper nesting becomes hard to read. Two common ways to flatten it:

- combine the conditions with `&&` when both must hold,
- use an **early exit**: handle the error or special case first and stop (in a function, `return`; in a loop,
  `continue`), so the main logic is not indented.

## Building good conditions

| Goal | Condition |
|---|---|
| value between 1 and 10 inclusive | `$n >= 1 && $n <= 10` |
| one of several values | `$role === "admin" \|\| $role === "editor"` (or `in_array`, Module 5) |
| not empty text | `$name !== ""` or `trim($name) !== ""` |
| variable / array key exists and is not null | `isset($data["email"])` |
| missing, null or falsy | `empty($data["email"])` |
| even number | `$n % 2 === 0` |

`isset()` and `empty()` are language constructs that never warn about a missing variable or key, which makes
them useful for optional input. Be careful with `empty()`: it is also true for `"0"` and `0`, which may be valid
values (a quantity of 0, a PIN starting with 0).

## The alternative syntax for templates

In files that mix HTML and PHP, braces become hard to match. PHP offers a colon form that ends with `endif;`:

```php
<?php if ($isLoggedIn): ?>
    <p>Welcome back!</p>
<?php else: ?>
    <a href="/login">Sign in</a>
<?php endif; ?>
```

It behaves exactly like the brace version. You will meet it in templates (views) in Module 16. In plain PHP
files use braces.

## Formatting and style

PSR-12, the coding style most PHP projects follow, puts one space after `if`, keeps the opening brace on the same
line, and writes `elseif` as one word. Following it makes your code look familiar to every PHP developer.
""",
    code=[
        C("Grades with elseif and a nested decision", r"""
<?php
declare(strict_types=1);

$score = 78;

if ($score >= 90) {
    $grade = "A";
} elseif ($score >= 75) {
    $grade = "B";
} elseif ($score >= 60) {
    $grade = "C";
} else {
    $grade = "F";
}
echo "Score $score gives grade $grade\n";

if ($score >= 60) {
    echo "Result: pass\n";
    if ($score >= 75) {
        echo "Eligible for the merit list\n";
    }
} else {
    echo "Result: fail\n";
}
""", r"""
Score 78 gives grade B
Result: pass
Eligible for the merit list
""", r"""
- The chain tests 90 first: 78 is not >= 90, so PHP moves on; 78 >= 75 is true, so `$grade` becomes `"B"` and
  the remaining branches are skipped.
- The second `if` shows nesting: the inner check for the merit list runs only for students who passed.
- If `$score` were 50, the `else` branches would assign `"F"` and print `Result: fail`.
"""),
        C("Combined conditions and truthiness", r"""
<?php
declare(strict_types=1);

$year = 2024;
$isLeap = ($year % 4 === 0 && $year % 100 !== 0) || $year % 400 === 0;
echo $year, $isLeap ? " is" : " is not", " a leap year\n";

$year = 1900;
$isLeap = ($year % 4 === 0 && $year % 100 !== 0) || $year % 400 === 0;
echo $year, $isLeap ? " is" : " is not", " a leap year\n";

$year = 2000;
$isLeap = ($year % 4 === 0 && $year % 100 !== 0) || $year % 400 === 0;
echo $year, $isLeap ? " is" : " is not", " a leap year\n";

$username = "";
if ($username) {
    echo "Welcome, $username\n";
} else {
    echo "Please enter a username\n";
}

$form = ["email" => "ana@example.com", "quantity" => "0"];
if (isset($form["email"])) {
    echo "Email given: ", $form["email"], "\n";
}
if (!isset($form["phone"])) {
    echo "No phone number\n";
}
if (empty($form["quantity"])) {
    echo "empty() treats quantity \"0\" as empty\n";
}
""", r"""
2024 is a leap year
1900 is not a leap year
2000 is a leap year
Please enter a username
Email given: ana@example.com
No phone number
empty() treats quantity "0" as empty
""", r"""
- The leap-year rule is one boolean expression: divisible by 4 but not by 100, or divisible by 400. The
  parentheses group the `&&` part explicitly. 1900 is divisible by 100 but not by 400, so it is not a leap year.
- Repeating the same three lines for three years is clumsy; the loops lesson removes this repetition.
- An empty string is falsy, so the `else` branch asks for a username.
- `isset()` checks that the key exists and is not null, without a warning for the missing `phone` key.
- `empty("0")` is true. That is why `empty()` is a poor check for numeric input where 0 is a legal value.
"""),
    ],
    after=r"""
## Common mistakes

- **`=` instead of `===` in a condition.** `if ($role = "admin")` assigns and is always true.
- **Wrong order of overlapping ranges.** Put the narrowest (highest) range first.
- **Missing braces.** A second statement added under a brace-less `if` always runs.
- **Using `empty()` on values where 0 is valid.** Check `isset()` and then compare explicitly.
- **Deep nesting.** More than two levels is a sign you need combined conditions or early exits.

## Key points

- `if` / `elseif` / `else` runs exactly one branch: the first whose condition is true.
- Conditions use truthiness; prefer explicit comparisons with `===`.
- `isset()` and `empty()` test optional values without warnings.
- The colon syntax (`if: ... endif;`) is for HTML templates.
""",
    links=links("control", "comparisons"),
)

# ---------------------------------------------------------------------------------------------------------
L2 = L(
    "Choosing Between Values with switch and match",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- write a `switch` statement with `case`, `break` and `default`,
- explain fall-through and when it is useful or dangerous,
- use the `match` expression and explain how it differs from `switch`,
- use `match (true)` for range-based decisions and handle `UnhandledMatchError`.

## switch

When one value is compared against many possible constants, a long `if`/`elseif` chain becomes repetitive.
`switch` compares an expression with each `case` label in turn:

```php
switch ($command) {
    case "start":
        echo "Starting\n";
        break;
    case "stop":
        echo "Stopping\n";
        break;
    default:
        echo "Unknown command\n";
}
```

Three rules you must know:

1. Execution starts at the first matching `case` and **continues through the following cases** until it meets
   `break` (or the end of the switch). This is called **fall-through**.
2. `default` runs when no case matches. It is optional but almost always a good idea.
3. `switch` compares with **loose** equality (`==`), so `switch ("1")` matches `case 1:`.

Fall-through is useful for grouping labels that share the same code (`case "Sat": case "Sun":`). A *forgotten*
`break` is one of the most common bugs in languages with `switch`; if you use fall-through on purpose, add a
comment so readers know it is deliberate.

## match (PHP 8)

`match` is an **expression**: it produces a value that you can assign, return or print.

```php
$label = match ($statusCode) {
    200, 201 => "OK",
    404 => "Not found",
    default => "Other",
};
```

| | `switch` | `match` |
|---|---|---|
| Kind | statement | expression (returns a value) |
| Comparison | loose `==` | strict `===` |
| Fall-through | yes, unless `break` | never; each arm is separate |
| Several values per branch | stacked `case` labels | comma-separated conditions |
| Branch body | any statements | one expression |
| No match and no default | nothing happens | throws `UnhandledMatchError` |

The strict comparison and the error on unhandled values make `match` safer: a typo or a new value that you forgot
to handle is reported immediately instead of being silently ignored.

### match (true)

Each arm of `match` can be any expression. Matching against `true` picks the first arm whose condition is true,
which gives a compact form of an `if`/`elseif` chain that returns a value:

```php
$grade = match (true) {
    $score >= 90 => "A",
    $score >= 75 => "B",
    default => "C",
};
```

### When to use which

- Use `match` when you compute **one value** from another (status codes, labels, prices, grades).
- Use `switch` (or `if`) when each branch must run **several statements** with side effects.
- Use `if`/`elseif` when conditions involve different variables or complex logic.
""",
    code=[
        C("switch with grouping and fall-through", r"""
<?php
declare(strict_types=1);

$day = "Sat";
switch ($day) {
    case "Sat":
    case "Sun":
        $type = "weekend";
        break;
    case "Fri":
        $type = "almost weekend";
        break;
    default:
        $type = "weekday";
}
echo "$day is a $type\n";

$level = 2;
echo "Membership level $level includes:\n";
switch ($level) {
    case 1:
        echo "- Bronze perks\n";
        // no break: higher levels also get lower perks
    case 2:
        echo "- Silver perks\n";
        // no break
    case 3:
        echo "- Gold perks\n";
}

$input = "1";
switch ($input) {
    case 1:
        echo "switch matched the string \"1\" with the int 1\n";
        break;
}
""", r"""
Sat is a weekend
Membership level 2 includes:
- Silver perks
- Gold perks
switch matched the string "1" with the int 1
""", r"""
- `"Sat"` matches the first label; because there is no `break` after it, execution falls into the `"Sun"` code,
  which is exactly what we want for grouped labels. The `break` then leaves the switch.
- In the membership example fall-through is used on purpose: level 2 starts at `case 2` and continues into
  `case 3`, so it prints Silver and Gold but not Bronze. The comments mark the fall-through as deliberate.
- The last switch shows loose comparison: the string `"1"` matches `case 1`.
"""),
        C("match expressions", r"""
<?php
declare(strict_types=1);

$status = 404;
$message = match ($status) {
    200, 201 => "OK",
    301, 302 => "Redirect",
    404 => "Not found",
    500 => "Server error",
    default => "Unknown",
};
echo "$status: $message\n";

$score = 82;
$grade = match (true) {
    $score >= 90 => "A",
    $score >= 75 => "B",
    $score >= 60 => "C",
    default => "F",
};
echo "Grade: $grade\n";

echo match ("1") {
    1 => "int one",
    "1" => "string one",
}, "\n";

$size = "XL";
try {
    $price = match ($size) {
        "S" => 10,
        "M" => 12,
        "L" => 14,
    };
    echo "Price: $price\n";
} catch (UnhandledMatchError $e) {
    echo get_class($e), ": ", $e->getMessage(), "\n";
}
""", r"""
404: Not found
Grade: B
string one
UnhandledMatchError: Unhandled match case 'XL'
""", r"""
- The first `match` maps a status code to a label. Several values can share an arm (`200, 201`).
- `match (true)` evaluates the arms from top to bottom and picks the first condition that is `true`: 82 is not
  >= 90 but is >= 75, so the grade is `"B"`.
- `match` compares strictly, so the string `"1"` skips the int arm and matches `"1"`.
- `"XL"` has no arm and there is no `default`, so `match` throws `UnhandledMatchError`. The `catch` block
  (Module 12) prints the class name and its message instead of stopping the script.
"""),
    ],
    after=r"""
## Common mistakes

- **Forgetting `break` in a switch.** The following case runs too. Add `break` or a comment for deliberate fall-through.
- **Relying on loose comparison in switch.** `switch ($input)` with mixed strings and numbers can match the wrong case; `match` avoids this.
- **Leaving out `default` in a match whose input can vary.** Unhandled values throw `UnhandledMatchError`;
  add `default` or validate the input first.
- **Trying to put several statements in a match arm.** An arm is a single expression; call a function if you
  need more.
- **Forgetting the semicolon after a `match` used in an assignment.** The whole `match (...) { ... }` is an expression.

## Key points

- `switch` is a statement with loose comparison and fall-through.
- `match` is an expression with strict comparison, no fall-through and an error for unhandled values.
- `match (true)` turns a chain of range checks into one expression.
""",
    links=links("match", "control"),
)

# ---------------------------------------------------------------------------------------------------------
L3 = L(
    "Repeating Work with Loops",
    55,
    r"""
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
""",
    code=[
        C("while and do-while", r"""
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
""", r"""
Doubled after 10 years: 2,158.92
Attempt 1
Attempt 2
Attempt 3
Runs once even though 10 is not below 5
Done
""", r"""
- The `while` loop does not know in advance how many years are needed. Each pass grows the balance by 8% and
  counts a year; after 9 years the balance is 1999.00, after 10 it is 2158.92, so the loop stops.
- `number_format` adds a thousands separator by default, so the value prints as `2,158.92`.
- The first `do ... while` runs three times: the check `$attempt < 3` happens after each pass.
- The second `do ... while` shows the key difference: the body runs once although the condition is false.
- The final `while` starts with a false condition, so its body never runs.
"""),
        C("for loops and a nested table", r"""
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
""", r"""
10 7 4 1
   1   2   3   4
   2   4   6   8
   3   6   9  12
   4   8  12  16
*
**
***
****
""", r"""
- The first `for` counts down in steps of 3: 10, 7, 4, 1; the next value, -2, fails `$i > 0`.
- In the table, the outer loop chooses the row and the inner loop prints four columns for it. `printf("%4d", ...)`
  prints a number right-aligned in four characters, so the columns line up.
- After the inner loop finishes, `echo "\n"` ends the row.
- `str_repeat("*", $row)` builds a string of `$row` stars, giving a growing triangle.
"""),
        C("foreach with break and continue", r"""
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
""", r"""
Wed: sensor error, skipped
Sat: heat alert at 41, stopping
Days averaged: 4
Average: 33.3
""", r"""
- The array maps each day (key) to a temperature (value); `foreach ($temperatures as $day => $t)` gives both.
- `-999` marks a broken reading: `continue` skips the rest of that pass, so Wednesday is not added.
- On Saturday the temperature reaches 41 and `break` ends the whole loop; Sunday is never processed.
- Mon, Tue, Thu and Fri were added: 31 + 35 + 29 + 38 = 133 over 4 days = 33.25, rounded to one decimal 33.3.
"""),
    ],
    after=r"""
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
""",
    links=links("control", "foreach"),
)

# ---------------------------------------------------------------------------------------------------------
PRACTICE = L(
    "Practice: Conditions and Loops",
    70,
    r"""
## Learning objectives

- Choose the right conditional and loop construct for a problem.
- Trace loops by hand and fix infinite and off-by-one loops.

## Exercise 1 (beginner): FizzBuzz

Print the numbers 1 to 15, but print `Fizz` for multiples of 3, `Buzz` for multiples of 5 and `FizzBuzz` for
multiples of both. Think about the order of your checks: which condition must come first?

## Exercise 2 (intermediate): digits of a number

For `$number = 9071`, use a `while` loop with `% 10` and `intdiv(..., 10)` to compute the sum of its digits
(17), the number of digits (4) and the number written backwards (1709).

## Exercise 3 (advanced): prime numbers

Print all prime numbers up to 50 on one line. A number is prime if it is at least 2 and no number from 2 up to
its square root divides it. Use nested loops and `break` to stop testing as soon as a divisor is found.

## Exercise 4 (debugging): the loop that never ends

This loop should print the odd numbers below 10, but it hangs forever. Explain why and fix it.

```php
<?php
declare(strict_types=1);

$i = 1;
while ($i < 10) {
    if ($i % 2 == 0) {
        continue;
    }
    echo $i, " ";
    $i++;
}
```

**What is wrong:** when `$i` becomes 2, `continue` jumps back to the condition *before* `$i++` runs. `$i` stays 2
forever. Fixes: increment before `continue`, or use a `for` loop whose step always runs, or step by 2 from 1.

## Exercise 5 (real-world scenario): cash machine

A cash machine has notes of 2000, 500, 200, 100, 50, 20 and 10. Given a requested amount, first check it is
positive and a multiple of 10 (otherwise print an error). Then hand out as few notes as possible by taking as
many of the largest note as fit, then the next, and print each note used. Test it with 2780.
""",
    code=[
        C("Solution 1: FizzBuzz", r"""
<?php
declare(strict_types=1);

for ($n = 1; $n <= 15; $n++) {
    echo match (true) {
        $n % 15 === 0 => "FizzBuzz",
        $n % 3 === 0 => "Fizz",
        $n % 5 === 0 => "Buzz",
        default => (string) $n,
    }, "\n";
}
""", r"""
1
2
Fizz
4
Buzz
Fizz
7
8
Fizz
Buzz
11
Fizz
13
14
FizzBuzz
""", r"""
- The check for 15 (both 3 and 5) must come first; otherwise 15 would match the `% 3` arm and print `Fizz`.
- `match (true)` returns the text for the first true condition; `default` turns the number into a string.
"""),
        C("Solution 2: digits of a number", r"""
<?php
declare(strict_types=1);

$number = 9071;
$rest = $number;
$sum = 0;
$digits = 0;
$reversed = 0;

while ($rest > 0) {
    $digit = $rest % 10;
    $sum += $digit;
    $digits++;
    $reversed = $reversed * 10 + $digit;
    $rest = intdiv($rest, 10);
}

echo "Number: $number\n";
echo "Sum of digits: $sum\n";
echo "Digit count: $digits\n";
echo "Reversed: $reversed\n";
""", r"""
Number: 9071
Sum of digits: 17
Digit count: 4
Reversed: 1709
""", r"""
- `% 10` takes the last digit (1, then 7, then 0, then 9); `intdiv(..., 10)` removes it.
- `$reversed * 10 + $digit` shifts the reversed number left and appends the digit: 1, 17, 170, 1709.
- The loop stops when no digits are left (`$rest` is 0). The original stays in `$number` because we work on a copy.
"""),
        C("Solution 3: prime numbers up to 50", r"""
<?php
declare(strict_types=1);

$primes = "";
for ($n = 2; $n <= 50; $n++) {
    $isPrime = true;
    for ($d = 2; $d * $d <= $n; $d++) {
        if ($n % $d === 0) {
            $isPrime = false;
            break;
        }
    }
    if ($isPrime) {
        $primes .= $n . " ";
    }
}
echo trim($primes), "\n";
""", r"""
2 3 5 7 11 13 17 19 23 29 31 37 41 43 47
""", r"""
- The outer loop tries every candidate from 2 to 50.
- The inner loop only tests divisors while `$d * $d <= $n`: if a number has a divisor larger than its square root,
  it also has one smaller than it, which would already have been found.
- `break` stops the inner loop at the first divisor; the outer loop continues with the next number.
- `trim` removes the trailing space added after the last prime.
"""),
        C("Solution 4: fixed odd-number loop", r"""
<?php
declare(strict_types=1);

for ($i = 1; $i < 10; $i++) {
    if ($i % 2 === 0) {
        continue;
    }
    echo $i, " ";
}
echo "\n";
""", r"""
1 3 5 7 9
""", r"""
- In a `for` loop the step `$i++` runs after every pass, including passes ended by `continue`, so the loop
  always progresses.
- `===` replaces `==`; both work here, but strict comparison is the habit to build.
"""),
        C("Solution 5: cash machine", r"""
<?php
declare(strict_types=1);

$amount = 2780;
$notes = [2000, 500, 200, 100, 50, 20, 10];

if ($amount <= 0 || $amount % 10 !== 0) {
    echo "Error: amount must be a positive multiple of 10\n";
} else {
    echo "Dispensing $amount:\n";
    $remaining = $amount;
    $noteCount = 0;
    foreach ($notes as $note) {
        if ($remaining < $note) {
            continue;
        }
        $howMany = intdiv($remaining, $note);
        $remaining -= $howMany * $note;
        $noteCount += $howMany;
        echo "  $note x $howMany\n";
    }
    echo "Notes used: $noteCount\n";
}
""", r"""
Dispensing 2780:
  2000 x 1
  500 x 1
  200 x 1
  50 x 1
  20 x 1
  10 x 1
Notes used: 6
""", r"""
- The input check comes first, so the main logic only runs for valid amounts.
- For each note, `intdiv` gives how many fit and the remaining amount shrinks. After 2000, 500 and 200, 80 is
  left; 100 does not fit, so `continue` skips it; 50, 20 and 10 finish the job.
- Taking the largest note first is a *greedy* strategy; it gives the fewest notes for this set of notes.
"""),
    ],
)

# ---------------------------------------------------------------------------------------------------------
QUIZ = L(
    "Quiz: Conditions and Loops",
    25,
    r"""
## Learning objectives

- Check your understanding of conditional statements, `switch`, `match` and loops.

Answer every question before you read the answer key at the end.
""",
    quiz=[
        Q("output", "What does this print?", "`C`",
          "The first true branch wins. 95 >= 50 is already true, so `C` is chosen and the later branches are never tested. The ranges are in the wrong order.",
          code='<?php\n$s = 95;\nif ($s >= 50) { echo "C"; }\nelseif ($s >= 75) { echo "B"; }\nelseif ($s >= 90) { echo "A"; }'),
        Q("mcq", "Which loop always runs its body at least once?", 2,
          "`do ... while` checks its condition after the body.",
          options=["`while`", "`for`", "`do ... while`", "`foreach`"]),
        Q("multi", "Which statements about `match` are true?", [0, 2, 3],
          "`match` compares strictly, returns a value and throws `UnhandledMatchError` when nothing matches. It never falls through.",
          options=["It compares with `===`", "It falls through to the next arm without `break`",
                   "It is an expression that returns a value", "An unmatched value without `default` throws an error"]),
        Q("output", "What does this print?", "`BC`",
          "`2` matches `case 2`; there is no `break`, so execution falls through into `case 3` as well.",
          code='<?php\n$x = 2;\nswitch ($x) {\n    case 1: echo "A";\n    case 2: echo "B";\n    case 3: echo "C";\n}'),
        Q("truefalse", "`switch (\"1\")` matches `case 1:`.", True,
          "`switch` uses loose comparison (`==`), and `\"1\" == 1` is true."),
        Q("output", "What does this print?", "`1 2 4 5`",
          "`continue` skips the `echo` for 3; the loop then carries on with 4 and 5.",
          code='<?php\nfor ($i = 1; $i <= 5; $i++) {\n    if ($i === 3) { continue; }\n    echo $i, " ";\n}'),
        Q("fill", "Complete the loop header so it prints 0 2 4 6 8: `for ($i = 0; $i < 10; ____) { echo $i, \" \"; }`",
          "`$i += 2`", "The step adds 2 each pass, giving 0, 2, 4, 6, 8; 10 fails `$i < 10`."),
        Q("debug", "This should print 1 to 5 but prints 1 to 6. What is wrong?",
          "The condition `$i <= 5` is checked before the increment, but `$i` is printed after `$i++`, so the last pass prints 6. Print before incrementing (`echo $i; $i++;`) or start at 0.",
          "Trace the last pass: `$i` is 5, the condition is true, `$i++` makes it 6, then 6 is printed. Checking the first and last pass catches off-by-one errors.",
          code='<?php\n$i = 0;\nwhile ($i <= 5) {\n    $i++;\n    echo $i, " ";\n}'),
        Q("mcq", "How many times does the inner `echo` run?", 3,
          "The inner loop runs 4 times for each of the 3 outer passes: 3 x 4 = 12.",
          code='<?php\nfor ($a = 0; $a < 3; $a++) {\n    for ($b = 0; $b < 4; $b++) {\n        echo "*";\n    }\n}',
          options=["3", "4", "7", "12"]),
        Q("short", "When would you choose `while` over `for`?",
          "When the number of passes is not known in advance and the loop runs until a condition changes (e.g. until a balance doubles or input ends).",
          "`for` is clearest for counting a known number of steps; `while` expresses 'repeat until'."),
    ],
)

# ---------------------------------------------------------------------------------------------------------
ASSIGN = L(
    "Assignment: Exam Results Processor",
    90,
    r"""
## Learning objectives

- Combine loops, conditions and `match` to process a data set and produce a report.
- Handle invalid data without stopping the whole program.
""",
    assignment=A(
        "Exam Results Processor",
        r"""
Write `results.php`. It starts with this data (name => score):

```php
$students = ["Asha" => 91, "Ben" => 58, "Carlos" => 76, "Dina" => 64, "Eli" => 45, "Fatima" => 88, "Gita" => 105];
```

Valid scores are 0 to 100. For every student with a valid score, print the name, the score, the grade and
whether they passed. Grades: 90+ A, 75+ B, 60+ C, 50+ D, below 50 F; every grade except F is a pass. Invalid
scores must be reported and skipped. Finally print a summary: number of valid scores, passes, fails, the highest
and lowest score with the student's name, the average with two decimals, and how many students got each grade.

Expected output:

```text
Asha      91  A  pass
Ben       58  D  pass
Carlos    76  B  pass
Dina      64  C  pass
Eli       45  F  fail
Fatima    88  B  pass
Gita: invalid score 105, skipped
Valid scores: 6
Passed: 5, failed: 1
Highest: Asha (91)
Lowest: Eli (45)
Average: 70.33
Grades: A=1 B=2 C=1 D=1 F=1
```
""",
        [
            "Use `foreach` with keys to walk the students.",
            "Skip invalid scores with `continue` and print a message for them.",
            "Compute the grade with `match (true)`.",
            "Track highest and lowest score and the student who has it while looping (no sorting functions).",
            "Count grades in an array such as `$gradeCounts = [\"A\" => 0, ...]`.",
            "Print the student lines with `printf(\"%-8s %3d  %s  %s\\n\", ...)` and the summary exactly as shown.",
        ],
        [
            ("Loop over all students with correct handling of invalid scores", 20),
            ("Correct grade and pass/fail for each student using match", 20),
            ("Correct counts, highest, lowest and average", 25),
            ("Grade distribution counted and printed correctly", 15),
            ("Output format matches exactly", 10),
            ("Code quality: strict types, clear names, no repeated code", 10),
        ],
        [
            "Start `$highest` at -1 and `$lowest` at 101 so the first valid score replaces both.",
            "Compute the average only after the loop: `$sum / $validCount`.",
            "`$gradeCounts[$grade]++` increments the counter for that grade.",
        ],
        C("results.php", r"""
<?php
declare(strict_types=1);

$students = ["Asha" => 91, "Ben" => 58, "Carlos" => 76, "Dina" => 64, "Eli" => 45, "Fatima" => 88, "Gita" => 105];

$gradeCounts = ["A" => 0, "B" => 0, "C" => 0, "D" => 0, "F" => 0];
$validCount = 0;
$passed = 0;
$sum = 0;
$highest = -1;
$highestName = "";
$lowest = 101;
$lowestName = "";

foreach ($students as $name => $score) {
    if ($score < 0 || $score > 100) {
        echo "$name: invalid score $score, skipped\n";
        continue;
    }

    $grade = match (true) {
        $score >= 90 => "A",
        $score >= 75 => "B",
        $score >= 60 => "C",
        $score >= 50 => "D",
        default => "F",
    };
    $isPass = $grade !== "F";
    printf("%-8s %3d  %s  %s\n", $name, $score, $grade, $isPass ? "pass" : "fail");

    $validCount++;
    $sum += $score;
    $gradeCounts[$grade]++;
    if ($isPass) {
        $passed++;
    }
    if ($score > $highest) {
        $highest = $score;
        $highestName = $name;
    }
    if ($score < $lowest) {
        $lowest = $score;
        $lowestName = $name;
    }
}

echo "Valid scores: $validCount\n";
echo "Passed: $passed, failed: ", $validCount - $passed, "\n";
echo "Highest: $highestName ($highest)\n";
echo "Lowest: $lowestName ($lowest)\n";
echo "Average: ", number_format($sum / $validCount, 2), "\n";

$line = "Grades:";
foreach ($gradeCounts as $grade => $count) {
    $line .= " $grade=$count";
}
echo $line, "\n";
""", r"""
Asha      91  A  pass
Ben       58  D  pass
Carlos    76  B  pass
Dina      64  C  pass
Eli       45  F  fail
Fatima    88  B  pass
Gita: invalid score 105, skipped
Valid scores: 6
Passed: 5, failed: 1
Highest: Asha (91)
Lowest: Eli (45)
Average: 70.33
Grades: A=1 B=2 C=1 D=1 F=1
""", r"""
- The invalid-score check runs first; `continue` skips Gita without affecting any totals.
- `match (true)` turns the score into a grade with the ranges ordered from highest to lowest.
- `printf` pads the name to 8 characters and the score to 3, so the columns line up.
- Highest and lowest start outside the valid range, so the first valid student sets both.
- The average 422 / 6 = 70.333... is shown with two decimals.
- The grade line is built with `.=` in a second loop over `$gradeCounts`.
"""),
    ),
)

MODULE = MOD(
    "Control Flow: Conditions and Loops",
    "Make decisions with if, switch and match, and repeat work with while, do-while, for and foreach, "
    "including break, continue and nested loops.",
    [L1, L2, L3],
    PRACTICE,
    QUIZ,
    ASSIGN,
    concepts_title="Decisions and Loops",
    concepts_desc="Conditional statements, switch and match, and every kind of loop.",
)
