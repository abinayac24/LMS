<?php
declare(strict_types=1);

function line_total(int $qty, float $unitPrice): float
{
    if ($qty < 1 || $qty > 1000) {
        throw new InvalidArgumentException("Quantity must be 1-1000, got $qty");
    }
    if ($unitPrice <= 0) {
        throw new InvalidArgumentException('Unit price must be positive');
    }
    return round($qty * $unitPrice, 2);
}

foreach ([[3, 9.99], [0, 5.0], [2, -1.0]] as [$q, $p]) {
    try {
        echo line_total($q, $p), "\n";
    } catch (InvalidArgumentException $e) {
        echo 'rejected: ', $e->getMessage(), "\n";
    }
}
try {
    echo line_total('3', 9.99);
} catch (TypeError $e) {
    echo 'TypeError: ', substr($e->getMessage(), 0, 60), "...\n";
}
