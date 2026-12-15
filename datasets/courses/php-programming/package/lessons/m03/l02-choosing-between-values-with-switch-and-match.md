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

#### Example: switch with grouping and fall-through

```php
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
```

Expected output:

```text
Sat is a weekend
Membership level 2 includes:
- Silver perks
- Gold perks
switch matched the string "1" with the int 1
```

- `"Sat"` matches the first label; because there is no `break` after it, execution falls into the `"Sun"` code,
  which is exactly what we want for grouped labels. The `break` then leaves the switch.
- In the membership example fall-through is used on purpose: level 2 starts at `case 2` and continues into
  `case 3`, so it prints Silver and Gold but not Bronze. The comments mark the fall-through as deliberate.
- The last switch shows loose comparison: the string `"1"` matches `case 1`.

#### Example: match expressions

```php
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
```

Expected output:

```text
404: Not found
Grade: B
string one
UnhandledMatchError: Unhandled match case 'XL'
```

- The first `match` maps a status code to a label. Several values can share an arm (`200, 201`).
- `match (true)` evaluates the arms from top to bottom and picks the first condition that is `true`: 82 is not
  >= 90 but is >= 75, so the grade is `"B"`.
- `match` compares strictly, so the string `"1"` skips the int arm and matches `"1"`.
- `"XL"` has no arm and there is no `default`, so `match` throws `UnhandledMatchError`. The `catch` block
  (Module 12) prints the class name and its message instead of stopping the script.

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
