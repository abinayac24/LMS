"""Module 4: Functions, Type Declarations, Scope and Closures."""

from h import A, C, L, MOD, Q, links

L1 = L(
    "Functions, `strict_types`, Type Declarations and Named Arguments",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- declare reusable functions with scalar/object parameter types, return types (`int`, `string`, `void`), nullable types (`?string`), and union types (`int|float`),
- understand how `declare(strict_types=1);` prevents silent string-to-int coercion bugs at call sites,
- use default parameter values and PHP 8 **named arguments** cleanly (`formatPrice(amount: 42.5, currency: 'EUR')`).

## Modern typed PHP functions

In old PHP, passing `"15"` to a function expecting `int` silently coerced `"15"` (or worse, `"15abc"` in PHP 7!) into `15`. Modern PHP solves this cleanly:
1. Add parameter and return types: `function applyDiscount(float $price, int $percent): float`.
2. Add **`declare(strict_types=1);`** as the **first statement** in every `.php` file. Now passing `"15"` where `int` is expected throws a `TypeError` immediately instead of hiding data bugs! Note one nuance: `int` is still safely accepted where `float` is expected (`5` -> `5.0`), whereas `string` is strictly rejected.
3. Use nullable (`?string`) when `null` is valid, or union types (`int|float`) when either numeric type fits.

## Default values and named arguments

Parameters with default values (`string $currency = 'USD'`) must come after required parameters. Since PHP 8.0, callers can pass arguments by parameter name in any order and skip optional defaults cleanly: `createUser(name: 'Asha', active: false)`.

## Real-world application and common mistakes

Typed domain helpers, API validators, and service classes catch type mismatches instantly during unit testing instead of subtly storing corrupted strings into databases.

Common mistakes:
- Writing `declare(strict_types=1);` after other statements or inside a function (it MUST be the very first statement after `<?php`, and it applies per-file to calls made *from* that file!).
- Ignoring `void` vs `?string` return types — forgetting to `return` a value on one branch throws a `TypeError` at runtime.
""",
    code=[
        C(
            "Typed functions, strict_types, union types and named arguments",
            r"""<?php
declare(strict_types=1);

function formatMoney(int|float $amount, string $currency = 'USD', int $decimals = 2): string
{
    return $currency . ' ' . number_format((float) $amount, $decimals);
}

function findCode(?string $raw): ?string
{
    if ($raw === null) {
        return null;
    }
    $clean = strtoupper(trim($raw));
    return $clean === '' ? null : $clean;
}

echo formatMoney(49.5) . "\n";
echo formatMoney(decimals: 0, amount: 1500, currency: 'JPY') . "\n";
echo "Null test: " . (findCode(null) ?? 'none') . "\n";
echo "Code test: " . (findCode('  php-8 ') ?? 'none') . "\n";

try {
    // strict_types=1 rejects string '10' for int $decimals
    echo formatMoney(10, decimals: '2');
} catch (TypeError $e) {
    echo "Caught TypeError: strict types rejected string!\n";
}
""",
            output=r"""
USD 49.50
JPY 1,500
Null test: none
Code test: PHP-8
Caught TypeError: strict types rejected string!
""",
            explain=r"""
- Named arguments (`decimals: 0, amount: 1500, currency: 'JPY'`) skip middle defaults and self-document call sites.
- Because `declare(strict_types=1);` is enabled, passing `'2'` for `int $decimals` throws a `TypeError` immediately instead of coercing silently.
""",
        ),
    ],
    links=links("functions", "arguments", "declarations"),
)

L2 = L(
    "Variable Scope, Closures (`use`), Arrow Functions and Recursion",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain PHP function scope (why outer variables are invisible inside functions unless passed explicitly) and avoid the `global` keyword anti-pattern,
- write anonymous functions (**closures**) that capture outer state with `use ($var)` and single-expression **arrow functions** (`fn($x) => ...`),
- pass callbacks to built-in helpers and implement base-cased recursive functions safely.

## Function scope: explicit parameters beat `global`

Unlike JavaScript or Python (where functions can read module-level variables implicitly), PHP functions have **strict local scope**: a function cannot see outer script variables at all unless you pass them in as parameters! While PHP has a `global $db;` keyword, using it creates hidden coupling and breaks unit tests — always pass dependencies and values cleanly through function arguments.

## Closures (`function() use ($x)`) and Arrow functions (`fn() =>`)

An **anonymous function (closure)** can be assigned to a variable (`$fn = function(...) { ... };`) or passed as a `callable` callback to `array_map`, `array_filter`, and `usort`:
- Multi-line closure: captures outer variables explicitly by value via **`use ($taxRate)`** (or `use (&$count)` by reference).
- Short **arrow function** (PHP 7.4+): **`fn(float $p): float => $p * (1 + $taxRate)`** automatically captures outer variables **by value** without needing `use (...)`, making single-expression callbacks remarkably clean!

## Recursion

A recursive function calls itself on a smaller subproblem until hitting an explicit **base case** (`if ($n <= 1) return 1;`). For Fibonacci or tree walks, pass an associative cache `array &$memo = []` or use an iterative loop to avoid exponential re-computation or stack overflow.

## Real-world application and common mistakes

Middleware pipelines, route callbacks, collection sorting comparators, and HTML escaping helpers rely on closures and arrow functions. Avoid omitting the return type on callbacks where clarity helps, and remember that regular `function ()` closures do *not* see outer variables unless listed in `use (...)`!
""",
    code=[
        C(
            "Scope isolation, closures with use(), arrow functions and recursion",
            r"""<?php
declare(strict_types=1);

$taxRate = 0.10;
$addTax = fn(float $price): float => round($price * (1.0 + $taxRate), 2);

$applyDiscount = function (float $price, string $tier) use ($addTax): float {
    $factor = match ($tier) {
        'vip' => 0.85,
        'member' => 0.95,
        default => 1.0,
    };
    return $addTax($price * $factor);
};

echo "Regular 100: " . number_format($applyDiscount(100.0, 'std'), 2) . "\n";
echo "VIP 100    : " . number_format($applyDiscount(100.0, 'vip'), 2) . "\n";

// Recursive memoized Fibonacci
function fib(int $n, array &$memo = []): int
{
    if ($n <= 1) {
        return $n;
    }
    if (isset($memo[$n])) {
        return $memo[$n];
    }
    return $memo[$n] = fib($n - 1, $memo) + fib($n - 2, $memo);
}

echo "Fib(10) = " . fib(10) . ", Fib(35) = " . fib(35) . "\n";
""",
            output=r"""
Regular 100: 110.00
VIP 100    : 93.50
Fib(10) = 55, Fib(35) = 9227465
""",
            explain=r"""
- The arrow function `fn(float $price) => ...` captures `$taxRate` automatically by value without `use ($taxRate)`.
- `function (...) use ($addTax)` requires `use ($addTax)` explicitly because normal closures keep scope isolated.
- Passing `&$memo` caches intermediate Fibonacci terms so `fib(35)` executes in linear time.
""",
        ),
    ],
    links=links("scope", "anonymous", "arrow"),
)

PRACTICE = L(
    "Practice: Functions, Closures and Strict Types",
    50,
    r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- write strict-typed utilities with `callable` parameters, nullable return guards, and reference counters,
- use arrow functions and closures cleanly for data pipelines,
- diagnose missing `use ($var)` capture errors and weak vs strict type traps.

## Exercise 1 (beginner): Clamp and percentage helper

Write `clampInt(int $val, int $min, int $max): int` and verify below-min, in-range, and above-max values cleanly.

## Exercise 2 (intermediate): Higher-order `retry` runner

Implement `retryOperation(callable $fn, int $maxAttempts): mixed` that invokes `$fn($attempt)`, catches `RuntimeException`, retries up to `$maxAttempts`, and returns the result once successful.

## Exercise 3 (intermediate): Closure factory (`makeMultiplier`)

Write `makeMultiplier(float $factor): Closure` returning an arrow function that multiplies inputs by `$factor`.

## Exercise 4 (debugging): Missing `use ($limit)` inside closure

```php
$limit = 100;
$isValid = function (int $x): bool {
    return $x <= $limit; // BUG: Undefined variable $limit inside regular closure!
};
```
Either add `use ($limit)` to `function (int $x) use ($limit): bool` or rewrite concisely as an arrow function `fn(int $x): bool => $x <= $limit;`!

## Exercise 5 (advanced): Recursive array-tree sum

Write recursive `sumNested(array $items): int` handling arbitrarily nested integer arrays (`[1, [2, [3, 4]], 5]`).

## Walkthrough notes

Notice how PHP's type system works cleanly with `Closure` vs `callable`: `callable` accepts functions, closures, and `[obj, 'method']` pairs, whereas `Closure` specifies an actual anonymous/arrow function object. In Exercise 5, testing `is_array($item)` cleanly splits the recursive branch from the integer base case.
""",
    code=[
        C(
            "Solutions 1, 2, 3 & 5: clampInt, retry callable, closure factory and recursive sum",
            r"""<?php
declare(strict_types=1);

function clampInt(int $val, int $min, int $max): int
{
    return max($min, min($max, $val));
}

function makeMultiplier(float $factor): Closure
{
    return fn(int|float $n): float => $n * $factor;
}

function retryOp(callable $op, int $maxAttempts): mixed
{
    for ($attempt = 1; $attempt <= $maxAttempts; $attempt++) {
        try {
            return $op($attempt);
        } catch (RuntimeException $e) {
            if ($attempt === $maxAttempts) {
                throw $e;
            }
        }
    }
    return null;
}

function sumNested(array $items): int
{
    $total = 0;
    foreach ($items as $item) {
        $total += is_array($item) ? sumNested($item) : (int) $item;
    }
    return $total;
}

echo "Clamp: " . clampInt(-5, 0, 10) . ", " . clampInt(7, 0, 10) . ", " . clampInt(99, 0, 10) . "\n";
$double = makeMultiplier(2.5);
echo "2.5 x 4 = " . $double(4) . "\n";

$res = retryOp(function (int $try): string {
    if ($try < 3) {
        throw new RuntimeException("Temporary hiccup #$try");
    }
    return "Connected on try #$try";
}, 4);
echo $res . "\n";
echo "Nested sum: " . sumNested([1, [2, [3, 4]], 5]) . "\n";
""",
            output=r"""
Clamp: 0, 7, 10
2.5 x 4 = 10
Connected on try #3
Nested sum: 15
""",
            explain=r"""
- `makeMultiplier` returns a `Closure` carrying `$factor` safely after `makeMultiplier` returns.
- `sumNested` handles arbitrary nesting depth by recursing whenever `is_array($item)` is true.
""",
        ),
    ],
    after=r"""
## How to work through these exercises

Try each function exercise without looking at the walkthrough first. Decide the signature before the body: which parameters, which types, which return value and what should happen for a bad argument. Then call the function with an ordinary value, a boundary value (zero, empty, the maximum) and an invalid value, and read the results critically. Closures are easiest to understand by tracing which variables they captured and when, so add a temporary `var_dump()` inside the closure whenever its behaviour surprises you.
""",
    links=links("functions", "anonymous", "arrow"),
)

QUIZ = L(
    "Quiz: Functions, Type Safety and Closures",
    20,
    r"""
## Learning objectives

Verify your understanding of PHP 8 strict types, named arguments, local function scope, `use (...)` captures, arrow functions, and recursion.

## Instructions

Complete each question independently before reviewing the Answer Key explanations.
""",
    quiz=[
        Q(
            "mcq",
            "Where must `declare(strict_types=1);` appear in a PHP file?",
            0,
            "`declare(strict_types=1);` must be the very first statement after `<?php` in the file where strict caller checking is desired.",
            options=[
                "As the very first statement right after <?php",
                "Inside each function body",
                "In php.ini only",
                "Anywhere before calling a function",
            ],
        ),
        Q(
            "truefalse",
            "An arrow function (`fn($x) => $x + $y`) captures outer `$y` automatically by value without requiring a `use ($y)` clause.",
            True,
            "Arrow functions inherit outer variables automatically by value, whereas `function ($x)` closures require `use ($y)`.",
        ),
        Q(
            "short",
            "Why is using the `global $conn;` keyword inside PHP functions discouraged in modern applications?",
            "It creates hidden dependencies on global mutable state, making functions unpredictable and hard to isolate in unit tests; pass `$conn` explicitly as a parameter instead.",
            "Dependency injection via explicit parameters keeps code modular and testable.",
        ),
        Q(
            "debug",
            "With `declare(strict_types=1);`, calling `add(int $a, int $b)` as `add('3', 4)` fails. What exception does PHP throw?",
            "`TypeError`, because strict mode disables automatic string-to-int coercion at call sites.",
            "Strict types catch mismatched caller types immediately.",
        ),
        Q(
            "mcq",
            "Which syntax defines a function parameter that accepts an `int`, a `float`, or `null`?",
            2,
            "PHP 8 union types allow combining multiple types plus `null`, e.g. `int|float|null`.",
            options=["?int|float", "any<int,float>", "int|float|null", "mixed(int,float)"],
        ),
    ],
)

ASSIGN = L(
    "Assignment: Composable Tax & Pricing Function Pipeline",
    50,
    r"""
## Learning objectives

- design clean strict-typed PHP 8 functions using union types (`int|float`), nullable return types, named arguments, closures, and arrow functions,
- apply a configurable list of callable pricing rules cleanly in sequence,
- guard invalid quantities and rates cleanly without relying on `global` variables.

## Design notes and edge cases

Build a strict-typed functional pricing toolkit:
1. Define `makePercentDiscount(float $percent): Closure` clamping invalid percentages (`<= 0` -> no discount, `>= 100` -> `InvalidArgumentException`).
2. Define `makeFlatCoupon(int|float $off): Closure` subtracting `$off` cleanly while clamping final price at `>= 0.0`.
3. Define `applyPipeline(int|float $basePrice, array $steps, float $taxRate = 0.08): float` running each `callable` step in `$steps` sequentially, applying `$taxRate`, and rounding to 2 decimals.
4. Test normal orders, named-argument overrides (`taxRate: 0.0`), zero-floor clamping when a big coupon exceeds price, and invalid percentage exception handling!
""",
    assignment=A(
        "Composable functional pricing pipeline",
        "Implement closure factories (`makePercentDiscount`, `makeFlatCoupon`) and `applyPipeline` using `strict_types=1`, named arguments, and union types.",
        [
            "Enable `declare(strict_types=1);`.",
            "Accept `int|float` for prices and coupon values cleanly.",
            "Validate percentage bounds (`< 0` or `>= 100` throws `InvalidArgumentException`).",
            "Clamp discounted totals at `>= 0.0` before tax so coupons never produce negative bills.",
            "Demonstrate normal pipeline, zero-tax named-argument call, big-coupon floor clamp, and exception catch.",
        ],
        [
            ("Strict types & closure factories", 30),
            ("Validation & >= 0 floor clamping", 25),
            ("Pipeline composition & named arguments", 25),
            ("Clean output & zero warnings", 20),
        ],
        ["Return `fn(float $total): float => ...` from each factory helper."],
        C(
            "Functional pricing pipeline reference solution",
            r"""<?php
declare(strict_types=1);

function makePercentDiscount(float $percent): Closure
{
    if ($percent < 0.0 || $percent >= 100.0) {
        throw new InvalidArgumentException("Discount percent must be in [0, 100).");
    }
    return fn(float $total): float => $total * (1.0 - $percent / 100.0);
}

function makeFlatCoupon(int|float $off): Closure
{
    if ($off < 0) {
        throw new InvalidArgumentException("Coupon cannot be negative.");
    }
    return fn(float $total): float => max(0.0, $total - (float) $off);
}

function applyPipeline(int|float $basePrice, array $steps, float $taxRate = 0.08): float
{
    if ($basePrice < 0) {
        throw new InvalidArgumentException("Base price cannot be negative.");
    }
    $current = (float) $basePrice;
    foreach ($steps as $step) {
        $current = (float) $step($current);
    }
    return round($current * (1.0 + $taxRate), 2);
}

$rules = [makePercentDiscount(15.0), makeFlatCoupon(20)];
echo "Standard 200: $" . number_format(applyPipeline(200, $rules), 2) . "\n";
echo "Tax-free 120: $" . number_format(applyPipeline(taxRate: 0.0, steps: $rules, basePrice: 120), 2) . "\n";
echo "Tiny order  : $" . number_format(applyPipeline(15, [makeFlatCoupon(50)]), 2) . "\n";

try {
    makePercentDiscount(120.0);
} catch (InvalidArgumentException $e) {
    echo "Caught invalid discount: " . $e->getMessage() . "\n";
}
""",
            output=r"""
Standard 200: $162.00
Tax-free 120: $82.00
Tiny order  : $0.00
Caught invalid discount: Discount percent must be in [0, 100).
""",
            explain=r"""
- Named arguments (`taxRate: 0.0, steps: $rules, basePrice: 120`) let callers pass arguments in any clear order.
- `max(0.0, $total - $off)` guarantees the `$50` coupon on a `$15` item clamps cleanly to `$0.00` instead of negative tax.
""",
        ),
    ),
)

MODULE = MOD(
    "Functions, Type Declarations and Closures",
    "Functions, declare(strict_types=1), scalar/nullable/union types, named arguments, local scope, closures, arrow functions and recursion.",
    [L1, L2],
    PRACTICE,
    QUIZ,
    ASSIGN,
    concepts_title="Typed functions and closures",
    concepts_desc="Type safety, named arguments, scope isolation and functional callbacks.",
)
