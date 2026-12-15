<?php
declare(strict_types=1);

$items = [
    ['sku' => 'KB-01', 'cat' => 'Peripherals', 'stock' => 10, 'price' => 75.0, 'active' => true],
    ['sku' => 'OLD-9', 'cat' => 'Legacy', 'stock' => 5, 'price' => 40.0, 'active' => false],
    ['sku' => 'MN-02', 'cat' => 'Displays', 'stock' => 4, 'price' => 300.0, 'active' => true],
    ['sku' => 'MS-03', 'cat' => 'Peripherals', 'stock' => 0, 'price' => 35.0, 'active' => true],
    ['sku' => 'DK-04', 'cat' => 'Peripherals', 'stock' => 6, 'price' => 125.0, 'active' => true],
];

$sellable = array_values(array_filter($items, fn(array $x): bool => $x['active'] && $x['stock'] > 0));
usort($sellable, fn($a, $b) => [($b['stock'] * $b['price']), $a['sku']] <=> [($a['stock'] * $a['price']), $b['sku']]);

echo "Sellable list contiguous? " . (array_is_list($sellable) ? 'yes' : 'no') . "\n";
foreach ($sellable as $item) {
    $val = $item['stock'] * $item['price'];
    echo "  {$item['sku']} ({$item['cat']}): $" . number_format($val, 2) . "\n";
}

$byCat = [];
foreach ($sellable as $item) {
    $byCat[$item['cat']] = ($byCat[$item['cat']] ?? 0.0) + ($item['stock'] * $item['price']);
}
arsort($byCat);
echo "Category totals:\n";
foreach ($byCat as $cat => $sum) {
    echo "  $cat => $" . number_format($sum, 2) . "\n";
}

$grandTotal = array_reduce($sellable, fn(float $acc, array $x): float => $acc + $x['stock'] * $x['price'], 0.0);
$index = array_column($items, null, 'sku');
echo "Grand valuation: $" . number_format($grandTotal, 2) . "\n";
echo "Lookup DK-04 price: $" . number_format($index['DK-04']['price'], 2) . "\n";
