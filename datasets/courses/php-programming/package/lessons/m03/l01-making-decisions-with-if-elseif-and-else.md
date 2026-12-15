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

#### Example: Grades with elseif and a nested decision

```php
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
```

Expected output:

```text
Score 78 gives grade B
Result: pass
Eligible for the merit list
```

- The chain tests 90 first: 78 is not >= 90, so PHP moves on; 78 >= 75 is true, so `$grade` becomes `"B"` and
  the remaining branches are skipped.
- The second `if` shows nesting: the inner check for the merit list runs only for students who passed.
- If `$score` were 50, the `else` branches would assign `"F"` and print `Result: fail`.

#### Example: Combined conditions and truthiness

```php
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
```

Expected output:

```text
2024 is a leap year
1900 is not a leap year
2000 is a leap year
Please enter a username
Email given: ana@example.com
No phone number
empty() treats quantity "0" as empty
```

- The leap-year rule is one boolean expression: divisible by 4 but not by 100, or divisible by 400. The
  parentheses group the `&&` part explicitly. 1900 is divisible by 100 but not by 400, so it is not a leap year.
- Repeating the same three lines for three years is clumsy; the loops lesson removes this repetition.
- An empty string is falsy, so the `else` branch asks for a username.
- `isset()` checks that the key exists and is not null, without a warning for the missing `phone` key.
- `empty("0")` is true. That is why `empty()` is a poor check for numeric input where 0 is a legal value.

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
