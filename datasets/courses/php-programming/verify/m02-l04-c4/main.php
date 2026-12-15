<?php
declare(strict_types=1);

$price = 19.99;
$quantity = (int) "3";
if ($quantity === 3) {
    echo "Three items\n";
}
$total = $price * $quantity;
echo "Total: $total\n";
