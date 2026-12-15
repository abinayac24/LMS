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
