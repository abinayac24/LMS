<?php
declare(strict_types=1);

$orders = [
    ['id' => 'O-1', 'customer' => 'Asha', 'total' => 120.0, 'paid' => true],
    ['id' => 'O-2', 'customer' => 'Bilal', 'total' => 45.0, 'paid' => false],
    ['id' => 'O-3', 'customer' => 'Cara', 'total' => 260.0, 'paid' => true],
];

$paid = array_values(array_filter($orders, fn(array $o): bool => $o['paid']));
usort($paid, fn(array $a, array $b): int => $b['total'] <=> $a['total']);

$labels = array_map(fn(array $o): string => "{$o['id']}:{$o['customer']} (\${$o['total']})", $paid);
echo "Paid sorted: " . implode(', ', $labels) . "\n";

$paidRevenue = array_reduce($paid, fn(float $acc, array $o): float => $acc + $o['total'], 0.0);
echo "Paid revenue: $" . number_format($paidRevenue, 2) . "\n";

$byId = array_column($orders, 'total', 'id');
echo "Lookup O-3 total: " . $byId['O-3'] . "\n";
