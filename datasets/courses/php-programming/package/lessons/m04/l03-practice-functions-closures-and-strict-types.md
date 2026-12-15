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

#### Example: Solutions 1, 2, 3 & 5: clampInt, retry callable, closure factory and recursive sum

```php
<?php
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
```

Expected output:

```text
Clamp: 0, 7, 10
2.5 x 4 = 10
Connected on try #3
Nested sum: 15
```

- `makeMultiplier` returns a `Closure` carrying `$factor` safely after `makeMultiplier` returns.
- `sumNested` handles arbitrary nesting depth by recursing whenever `is_array($item)` is true.

## How to work through these exercises

Try each function exercise without looking at the walkthrough first. Decide the signature before the body: which parameters, which types, which return value and what should happen for a bad argument. Then call the function with an ordinary value, a boundary value (zero, empty, the maximum) and an invalid value, and read the results critically. Closures are easiest to understand by tracing which variables they captured and when, so add a temporary `var_dump()` inside the closure whenever its behaviour surprises you.
