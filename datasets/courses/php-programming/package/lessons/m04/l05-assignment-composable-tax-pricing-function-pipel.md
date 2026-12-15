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

## Assignment: Composable functional pricing pipeline

Implement closure factories (`makePercentDiscount`, `makeFlatCoupon`) and `applyPipeline` using `strict_types=1`, named arguments, and union types.

### Requirements

1. Enable `declare(strict_types=1);`.
2. Accept `int|float` for prices and coupon values cleanly.
3. Validate percentage bounds (`< 0` or `>= 100` throws `InvalidArgumentException`).
4. Clamp discounted totals at `>= 0.0` before tax so coupons never produce negative bills.
5. Demonstrate normal pipeline, zero-tax named-argument call, big-coupon floor clamp, and exception catch.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Strict types & closure factories | 30 |
| Validation & >= 0 floor clamping | 25 |
| Pipeline composition & named arguments | 25 |
| Clean output & zero warnings | 20 |

### Hints

- Return `fn(float $total): float => ...` from each factory helper.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Functional pricing pipeline reference solution

```php
<?php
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
```

Expected output:

```text
Standard 200: $162.00
Tax-free 120: $82.00
Tiny order  : $0.00
Caught invalid discount: Discount percent must be in [0, 100).
```

- Named arguments (`taxRate: 0.0, steps: $rules, basePrice: 120`) let callers pass arguments in any clear order.
- `max(0.0, $total - $off)` guarantees the `$50` coupon on a `$15` item clamps cleanly to `$0.00` instead of negative tax.
