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
