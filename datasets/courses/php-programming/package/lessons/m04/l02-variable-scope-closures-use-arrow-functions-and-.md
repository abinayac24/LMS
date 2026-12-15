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

#### Example: Scope isolation, closures with use(), arrow functions and recursion

```php
<?php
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
```

Expected output:

```text
Regular 100: 110.00
VIP 100    : 93.50
Fib(10) = 55, Fib(35) = 9227465
```

- The arrow function `fn(float $price) => ...` captures `$taxRate` automatically by value without `use ($taxRate)`.
- `function (...) use ($addTax)` requires `use ($addTax)` explicitly because normal closures keep scope isolated.
- Passing `&$memo` caches intermediate Fibonacci terms so `fib(35)` executes in linear time.
