<?php
declare(strict_types=1);

const DISCOUNT_RATE = 0.10;
const TAX_RATE = 0.18;

$unitPrice = 249.50;
$quantity = 3;

$subtotal = $unitPrice * $quantity;
$discount = $subtotal * DISCOUNT_RATE;
$taxable = $subtotal - $discount;
$tax = $taxable * TAX_RATE;
$total = $taxable + $tax;

echo "Subtotal: ", number_format($subtotal, 2), "\n";
echo "Discount: -", number_format($discount, 2), "\n";
echo "Taxable:  ", number_format($taxable, 2), "\n";
echo "Tax 18%:  ", number_format($tax, 2), "\n";
echo "Total:    ", number_format($total, 2), "\n";
