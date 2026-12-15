<?php
declare(strict_types=1);

$item = "coffee";
$price = 3.5;
$qty = 3;

echo 'Single: $item costs $price\n', "\n";
echo "Double: $item costs $price\n";
echo "Braces: {$item}s are popular\n";

$total = $qty * $price;
echo "Total for $qty: $total\n";
echo "Escaped dollar: \$total\n";
