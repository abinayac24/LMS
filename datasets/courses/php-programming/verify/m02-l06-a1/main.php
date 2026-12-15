<?php
declare(strict_types=1);

const TAX_RATE = 0.08;
const FREE_SHIPPING_THRESHOLD = 50.0;
const SHIPPING_FEE = 4.99;

$item1Name = "Notebook";
$item1Price = 3.25;
$item1Qty = 4;
$item2Name = "Pen";
$item2Price = 1.10;
$item2Qty = 10;
$item3Name = "Backpack";
$item3Price = 24.90;
$item3Qty = 1;
$order = ["coupon" => 5.0];

$line1 = $item1Price * $item1Qty;
$line2 = $item2Price * $item2Qty;
$line3 = $item3Price * $item3Qty;
$subtotal = $line1 + $line2 + $line3;

$coupon = $order["coupon"] ?? 0.0;
$taxable = $subtotal - $coupon;
$tax = round($taxable * TAX_RATE, 2);
$shipping = $subtotal >= FREE_SHIPPING_THRESHOLD ? 0.0 : SHIPPING_FEE;
$total = $taxable + $tax + $shipping;

printf("%-10s %3d x %7.2f = %8.2f\n", $item1Name, $item1Qty, $item1Price, $line1);
printf("%-10s %3d x %7.2f = %8.2f\n", $item2Name, $item2Qty, $item2Price, $line2);
printf("%-10s %3d x %7.2f = %8.2f\n", $item3Name, $item3Qty, $item3Price, $line3);
printf("%-26s %8.2f\n", "Subtotal:", $subtotal);
printf("%-26s %8.2f\n", "Coupon:", -$coupon);
printf("%-26s %8.2f\n", "Tax (8%):", $tax);
printf("%-26s %8.2f\n", "Shipping:", $shipping);
printf("%-26s %8.2f\n", "Total:", $total);
