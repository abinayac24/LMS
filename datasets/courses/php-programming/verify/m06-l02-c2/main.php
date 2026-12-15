<?php
declare(strict_types=1);

$csvLine = "Keyboard:29.9,Mouse:12.5,Monitor:189,USB cable:4.75";
$total = 0.0;

printf("%-12s %10s\n", "Item", "Price");
echo str_repeat("-", 23), "\n";
foreach (explode(",", $csvLine) as $entry) {
    [$name, $price] = explode(":", $entry);
    $total += (float) $price;
    printf("%-12s %10s\n", $name, number_format((float) $price, 2));
}
echo str_repeat("-", 23), "\n";
printf("%-12s %10s\n", "Total", number_format($total, 2));
echo sprintf("Average: %.3f", $total / 4), "\n";
echo "European: " . number_format(1234.5, 2, ',', '.') . "\n";
echo "Discount: " . sprintf("%d%%", 15) . "\n";
echo "[" . str_pad("7", 3, "0", STR_PAD_LEFT) . "] [" . str_pad("ok", 6, "*", STR_PAD_BOTH) . "]\n";
