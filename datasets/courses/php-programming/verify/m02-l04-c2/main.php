<?php
declare(strict_types=1);

$quantity = "12";
$unitPrice = 2.5;
$inStock = "0";
$discount = null;

echo get_debug_type($quantity), " ", get_debug_type($unitPrice), " ",
    get_debug_type($inStock), " ", get_debug_type($discount), "\n";

$qty = (int) $quantity;
$total = $qty * $unitPrice;
$available = (bool) $inStock;
$appliedDiscount = $discount ?? 0;

echo "Quantity as int: $qty\n";
echo "Total: $total\n";
echo "In stock: ", $available ? "yes" : "no", "\n";
echo "Discount: $appliedDiscount\n";
