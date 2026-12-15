<?php
declare(strict_types=1);

const VM_HOURLY = 0.085;
const GB_HOURLY = 0.002;
const MONTH_HOURS = 730;
const TAX_RATE = 0.18;

$vmCount = 2;
$storageGb = 120;

$vmCost = $vmCount * VM_HOURLY * MONTH_HOURS;
$storageCost = $storageGb * GB_HOURLY * MONTH_HOURS;
$subtotal = $vmCost + $storageCost;
$tax = $subtotal * TAX_RATE;
$grandTotal = $subtotal + $tax;

$rule = str_repeat('=', 48) . "\n";
echo $rule;
printf("Cloud Cost Estimate (PHP %d.%d CLI)\n", PHP_MAJOR_VERSION, PHP_MINOR_VERSION);
echo $rule;
printf("%-26s %10s\n", "Item", "Monthly ($)");
echo str_repeat('-', 48) . "\n";
printf("%-26s %10s\n", "Compute (2 VMs x 730h)", number_format($vmCost, 2));
printf("%-26s %10s\n", "Storage (120 GB x 730h)", number_format($storageCost, 2));
printf("%-26s %10s\n", "Subtotal", number_format($subtotal, 2));
printf("%-26s %10s\n", "Tax (18%)", number_format($tax, 2));
echo str_repeat('-', 48) . "\n";
printf("%-26s %10s\n", "Grand Total", number_format($grandTotal, 2));
echo $rule;
