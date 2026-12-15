## Learning objectives

By the end of this lesson you will be able to:

- transform, filter, and reduce collections declaratively using `array_map`, `array_filter`, and `array_reduce`,
- sort arrays cleanly while understanding in-place modification (`sort`, `asort`, `usort`) and the PHP spaceship operator `<=>`,
- extract columns and re-key lookup tables rapidly with `array_column`.

## Functional array processing: watch parameter order!

PHP's core array functions work smoothly with arrow functions:
- **`array_map(fn($x) => ..., $arr)`**: Callback FIRST, array SECOND! Transforms every element while preserving associative keys.
- **`array_filter($arr, fn($x) => ...)`**: Array FIRST, callback SECOND! **Important trap:** `array_filter` preserves original keys (`[1 => ..., 3 => ...]`), so wrap indexed lists with `array_values(...)` if you want a 0-based list afterward!
- **`array_reduce($arr, fn($acc, $x) => ..., $initial)`**: Folds a sequence into a single total, map, or summary.
- **`array_column($rows, 'price', 'sku')`**: Extracts one field or indexes a table by `'sku'` in one C-speed call!

## Sorting with `usort` and `<=>`

All PHP `sort*` functions modify the array **in place** (via reference) and return `true`! Never write `$sorted = sort($items);` — `$sorted` becomes boolean `true`, erasing your array!
- `sort($list)` reindexes keys (`0, 1, 2...`); `asort($assoc)` keeps key-value pairs intact.
- **`usort($rows, fn($a, $b) => $b['total'] <=> $a['total'])`** uses the spaceship operator (`-1`, `0`, `1`) to sort complex records cleanly without writing multi-branch `if/else` comparators.

## Real-world application and common mistakes

Backend data pipelines build SKU lookup dictionaries with `array_column`, sort leaderboard dashboards with `usort` + `<=>`, and summarize revenue with `array_reduce`. Never assign `$x = sort($arr);`, and always remember `array_filter` keeps original array keys!

#### Example: array_map, array_filter, array_reduce, array_column and usort <=>

```php
<?php
declare(strict_types=1);

$orders = [
    ['id' => 'O-1', 'customer' => 'Asha', 'total' => 120.0, 'paid' => true],
    ['id' => 'O-2', 'customer' => 'Bilal', 'total' => 45.0, 'paid' => false],
    ['id' => 'O-3', 'customer' => 'Cara', 'total' => 260.0, 'paid' => true],
];

$paid = array_values(array_filter($orders, fn(array $o): bool => $o['paid']));
usort($paid, fn(array $a, array $b): int => $b['total'] <=> $a['total']);

$labels = array_map(fn(array $o): string => "{$o['id']}:{$o['customer']} (\${$o['total']})", $paid);
echo "Paid sorted: " . implode(', ', $labels) . "\n";

$paidRevenue = array_reduce($paid, fn(float $acc, array $o): float => $acc + $o['total'], 0.0);
echo "Paid revenue: $" . number_format($paidRevenue, 2) . "\n";

$byId = array_column($orders, 'total', 'id');
echo "Lookup O-3 total: " . $byId['O-3'] . "\n";
```

Expected output:

```text
Paid sorted: O-3:Cara ($260), O-1:Asha ($120)
Paid revenue: $380.00
Lookup O-3 total: 260
```

- `array_values(array_filter(...))` re-indexes filtered items sequentially starting at `0`.
- `usort` mutates `$paid` in place using the spaceship operator `$b['total'] <=> $a['total']` for descending sort.
- `array_column($orders, 'total', 'id')` builds an `['O-1' => 120.0, ...]` associative map in one call.
