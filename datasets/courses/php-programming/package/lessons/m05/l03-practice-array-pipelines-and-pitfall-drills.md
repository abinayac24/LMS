## Learning objectives

By the end of this practice lesson you will be able to:

- deduplicate, group, and rank arrays cleanly using associative maps and sorting functions,
- avoid the `$sorted = sort($arr)` return-boolean bug and `array_filter` sparse-key trap,
- merge multi-dimensional arrays cleanly with `array_replace_recursive` or spread.

## Exercise 1 (beginner): Top-3 unique scores

Deduplicate an integer array with `array_unique`, sort descending with `rsort`, and take the first 3 elements with `array_slice`.

## Exercise 2 (intermediate): Grouping sales by category

Write `groupSum(array $items, string $groupKey, string $valKey): array` summing totals per category and sorting highest revenue first using `arsort`.

## Exercise 3 (intermediate): Building an indexed lookup map

Use `array_column($users, null, 'id')` to index full user records by `'id'` cleanly for $O(1)$ lookups without scanning loops.

## Exercise 4 (debugging): Assigning the return value of `sort()`

```php
$nums = [30, 10, 20];
$sorted = sort($nums); // BUG: sort() returns bool (true), NOT the sorted array!
print_r($sorted);      // Prints 1!
```
Sort operates **in place**: call `sort($nums);` as a standalone statement and read `$nums` afterward!

## Exercise 5 (advanced): Multi-field `usort` leaderboard

Sort student records descending by `'score'`, breaking exact score ties alphabetically ascending by `'name'` (`[$b['score'], $a['name']] <=> [$a['score'], $b['name']]`).

## Walkthrough highlights

Notice how array tuple comparison `[$b['score'], $a['name']] <=> [$a['score'], $b['name']]` handles multi-column sorting cleanly in a single line: PHP compares element 0 first and falls back to element 1 only on ties! Meanwhile `arsort($totals)` sorts associative category sums descending while preserving category string keys.

#### Example: Solutions 1, 2, 3 & 5: unique top-3, groupSum, array_column and multi-key usort

```php
<?php
declare(strict_types=1);

// Ex 1: Top-3 unique scores
$scores = [72, 95, 88, 95, 64, 91];
$unique = array_unique($scores);
rsort($unique);
echo "Top 3: " . implode(', ', array_slice($unique, 0, 3)) . "\n";

// Ex 2: Group sum by category
$sales = [
    ['cat' => 'Books', 'amt' => 35.0],
    ['cat' => 'Hardware', 'amt' => 190.0],
    ['cat' => 'Books', 'amt' => 45.0],
];
$byCat = [];
foreach ($sales as $s) {
    $byCat[$s['cat']] = ($byCat[$s['cat']] ?? 0.0) + $s['amt'];
}
arsort($byCat);
foreach ($byCat as $cat => $sum) {
    echo "  $cat: $" . number_format($sum, 2) . "\n";
}

// Ex 5: Multi-key usort leaderboard
$players = [
    ['name' => 'Zara', 'score' => 90],
    ['name' => 'Asha', 'score' => 95],
    ['name' => 'Bilal', 'score' => 90],
];
usort($players, fn($a, $b) => [$b['score'], $a['name']] <=> [$a['score'], $b['name']]);
echo "Ranked: " . implode(' > ', array_map(fn($p) => "{$p['name']}({$p['score']})", $players)) . "\n";
```

Expected output:

```text
Top 3: 95, 91, 88
  Hardware: $190.00
  Books: $80.00
Ranked: Asha(95) > Bilal(90) > Zara(90)
```

- `rsort($unique)` sorts in place and re-indexes sequentially so `array_slice(..., 0, 3)` returns the top 3 cleanly.
- Tuple comparison `[$b['score'], $a['name']] <=> [$a['score'], $b['name']]` breaks Bilal/Zara 90-point ties alphabetically!

## How to work through these exercises

Solve each array exercise by writing down the input and the desired output on paper first, then decide which functions transform one into the other: filter, map, sort, group, reduce. Build the pipeline one step at a time and print the array after every step with `print_r()` or `json_encode()`; most array bugs are a wrong shape after one specific step, and the printout shows which one. Pay attention to whether a function returns a new array or changes its argument, because mixing these up is the most common mistake in this module.
