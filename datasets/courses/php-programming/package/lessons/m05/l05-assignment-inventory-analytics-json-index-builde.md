## Learning objectives

- combine `array_filter`, `array_map`, `array_reduce`, `array_column`, `usort` (`<=>`), and `array_values` cleanly,
- prevent sparse-key JSON serialization bugs after filtering,
- group inventory values safely without undefined-key warnings.

## Design notes and edge cases

Given an inventory dataset containing SKU, category, stock quantity, unit price, and `active` flag:
1. Filter active items (`active === true` AND `stock > 0`), remembering `array_values(...)` so the output list has contiguous keys `0..n-1`.
2. Sort filtered items by total stock value (`stock * price`) descending, breaking ties ascending by `sku`.
3. Compute per-category total stock value using an associative accumulator initialized safely via `?? 0.0`, sorted descending with `arsort`.
4. Compute grand inventory valuation with `array_reduce` and build an SKU lookup table with `array_column($items, null, 'sku')`.

## Submission checklist

Before you submit, run your pipeline on the sample data and on at least two inputs of your own: an empty list and a list with a duplicate or missing key. Check that each requirement is visible in the code, that the output keys and ordering match the brief exactly, and that no step changes the original input unexpectedly. Then read the reference solution only to compare design decisions: note one step it expresses differently from yours and decide which version is easier to read and why.

## Assignment: Inventory analytics with PHP array pipelines

Filter, sort, group, reduce, and index an inventory dataset using PHP array functions cleanly.

### Requirements

1. Enable `declare(strict_types=1);` and validate `array_is_list` on the filtered result.
2. Sort filtered items by `stock * price` descending, then `sku` ascending using `usort` + `<=>`.
3. Aggregate category valuation safely using `?? 0.0` and sort with `arsort`.
4. Verify SKU lookup via `array_column($items, null, 'sku')` and grand total with `array_reduce`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Filtering & contiguous list reindexing | 25 |
| Multi-key usort with spaceship operator | 25 |
| Safe category aggregation & arsort | 25 |
| array_column lookup & array_reduce total | 15 |
| Clean output & zero warnings | 10 |

### Hints

- Remember `array_values(array_filter(...))` restores `array_is_list(...) === true`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Inventory analytics reference solution

```php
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
```

Expected output:

```text
Sellable list contiguous? yes
  MN-02 (Displays): $1,200.00
  DK-04 (Peripherals): $750.00
  KB-01 (Peripherals): $750.00
Category totals:
  Peripherals => $1,500.00
  Displays => $1,200.00
Grand valuation: $2,700.00
Lookup DK-04 price: $125.00
```

- Both inactive `OLD-9` and out-of-stock `MS-03` are excluded cleanly, and `array_values` ensures contiguous list keys (`array_is_list === true`).
