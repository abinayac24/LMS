<?php
declare(strict_types=1);

// Ex 1: Welcome card
$divider = str_repeat('-', 34);
echo $divider . "\n";
printf("| %-30s |\n", "Learner: Bilal Khan");
printf("| %-30s |\n", "Track  : PHP 8 Backend");
echo $divider . "\n";

// Ex 2: Receipt calculation
$unitPrice = 29.50;
$qty = 3;
$subtotal = $unitPrice * $qty;
$tax = $subtotal * 0.08;
$total = $subtotal + $tax;
echo "Subtotal: $" . number_format($subtotal, 2) . "\n";
echo "Tax (8%): $" . number_format($tax, 2) . "\n";
echo "Total   : $" . number_format($total, 2) . "\n";

// Ex 4: Safe diagnostics
$mode = PHP_SAPI;
echo "Mode: $mode | Type check: " . get_debug_type($total) . "\n";
