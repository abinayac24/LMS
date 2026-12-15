<?php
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
