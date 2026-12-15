"""Module 5: Arrays and Functional Array Processing."""

from h import A, C, L, MOD, Q, links

L1 = L(
    "Indexed Arrays, Associative Arrays, Unpacking and Destructuring",
    50,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- create and manipulate PHP indexed lists (`['a', 'b']`) and associative dictionaries (`['host' => 'localhost']`),
- distinguish `isset($arr[$k])` (false for `null` values!) from `array_key_exists($k, $arr)` and use `??` safely,
- unpack arrays with the spread operator (`...$other`) and destructure elements cleanly (`[$first, $second] = ...`).

## One unified ordered-map structure

Unlike Python (`list` vs `dict`) or C# (`List<T>` vs `Dictionary<K, V>`), PHP has one core **`array`** type: an **ordered hash map** that maps `int` or `string` keys to arbitrary values while preserving insertion order!
- **List (indexed array)**: zero-based consecutive integer keys (`$nums = [10, 20, 30]; $nums[] = 40;`), checked in PHP 8.1+ with `array_is_list($nums)`.
- **Associative array**: named string keys (`$user = ['name' => 'Asha', 'role' => 'admin'];`), ideal for records, configs, and JSON rows.

## Safe key lookup: `isset` vs `array_key_exists`

Reading a missing key (`$user['age']`) triggers a PHP Warning (`Undefined array key "age"`). Protect lookups using:
- **`$user['age'] ?? 0`**: concise null-coalescing default when missing *or* `null`.
- **`array_key_exists('age', $user)`**: returns `true` even when the stored value is `null`, whereas `isset($user['age'])` returns `false` when the value is `null`!

## Spread operator (`...`) and destructuring

PHP supports `[...$a, ...$b]` for merging both indexed and string-keyed arrays (since PHP 8.1!) and compact destructuring `[$id, $name] = $row;` or keyed destructuring `['name' => $name] = $user;`.

## Real-world application and common mistakes

Request payloads, database rows (`FETCH_ASSOC`), configuration trees, and JSON API responses are represented almost everywhere as associative arrays. Beware removing elements with `unset($list[1])` inside a zero-indexed list — it leaves a key gap `[0, 2]` unless reindexed with `array_values($list)`!
""",
    code=[
        C(
            "Lists, associative arrays, spread merging, destructuring and key checks",
            r"""<?php
declare(strict_types=1);

$base = ['host' => 'localhost', 'port' => 5432];
$override = ['port' => 6432, 'tls' => true];
$config = [...$base, ...$override]; // PHP 8.1+ string-key spread!

echo "Host={$config['host']} Port={$config['port']} Timeout=" . ($config['timeout'] ?? 30) . "\n";

$row = ['note' => null];
echo "isset('note'): " . (isset($row['note']) ? 'true' : 'false') . "\n";
echo "key_exists('note'): " . (array_key_exists('note', $row) ? 'true' : 'false') . "\n";

// Destructuring & list reindexing
['host' => $h, 'port' => $p] = $config;
echo "Destructured: $h:$p\n";

$items = ['a', 'b', 'c'];
unset($items[1]);
$clean = array_values($items);
echo "Reindexed list? " . (array_is_list($clean) ? 'yes' : 'no') . ": " . implode(', ', $clean) . "\n";
""",
            output=r"""
Host=localhost Port=6432 Timeout=30
isset('note'): false
key_exists('note'): true
Destructured: localhost:6432
Reindexed list? yes: a, c
""",
            explain=r"""
- `[...$base, ...$override]` merges associative keys cleanly so later keys (`port => 6432`) override earlier ones.
- `unset($items[1])` turns `['a', 'b', 'c']` into `[0 => 'a', 2 => 'c']`; `array_values($items)` restores contiguous list indexes `[0, 1]`.
""",
        ),
    ],
    links=links("arrays", "array_funcs"),
)

L2 = L(
    "Higher-Order Array Functions (`array_map`, `array_filter`, `usort`) and `array_column`",
    50,
    r"""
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
""",
    code=[
        C(
            "array_map, array_filter, array_reduce, array_column and usort <=>",
            r"""<?php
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
""",
            output=r"""
Paid sorted: O-3:Cara ($260), O-1:Asha ($120)
Paid revenue: $380.00
Lookup O-3 total: 260
""",
            explain=r"""
- `array_values(array_filter(...))` re-indexes filtered items sequentially starting at `0`.
- `usort` mutates `$paid` in place using the spaceship operator `$b['total'] <=> $a['total']` for descending sort.
- `array_column($orders, 'total', 'id')` builds an `['O-1' => 120.0, ...]` associative map in one call.
""",
        ),
    ],
    links=links("array_funcs", "array_map", "sorting", "usort"),
)

PRACTICE = L(
    "Practice: Array Pipelines and Pitfall Drills",
    50,
    r"""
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
""",
    code=[
        C(
            "Solutions 1, 2, 3 & 5: unique top-3, groupSum, array_column and multi-key usort",
            r"""<?php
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
""",
            output=r"""
Top 3: 95, 91, 88
  Hardware: $190.00
  Books: $80.00
Ranked: Asha(95) > Bilal(90) > Zara(90)
""",
            explain=r"""
- `rsort($unique)` sorts in place and re-indexes sequentially so `array_slice(..., 0, 3)` returns the top 3 cleanly.
- Tuple comparison `[$b['score'], $a['name']] <=> [$a['score'], $b['name']]` breaks Bilal/Zara 90-point ties alphabetically!
""",
        ),
    ],
    after=r"""
## How to work through these exercises

Solve each array exercise by writing down the input and the desired output on paper first, then decide which functions transform one into the other: filter, map, sort, group, reduce. Build the pipeline one step at a time and print the array after every step with `print_r()` or `json_encode()`; most array bugs are a wrong shape after one specific step, and the printout shows which one. Pay attention to whether a function returns a new array or changes its argument, because mixing these up is the most common mistake in this module.
""",
    links=links("arrays", "array_funcs", "usort"),
)

QUIZ = L(
    "Quiz: Arrays and Array Functions",
    20,
    r"""
## Learning objectives

Test your command of PHP indexed vs associative arrays, `isset` vs `array_key_exists`, parameter ordering in higher-order array functions, and in-place sorting semantics.

## Instructions

Reason carefully through every code snippet before opening the Answer Key.
""",
    quiz=[
        Q(
            "debug",
            "Why does `$sorted = sort($items);` leave `$sorted` equal to `true` (`1`) instead of an array?",
            "`sort()` modifies `$items` in place by reference and returns a boolean indicating success; call `sort($items);` on its own line and use `$items`.",
            "All PHP `sort`, `asort`, `ksort`, and `usort` functions mutate in place.",
        ),
        Q(
            "truefalse",
            "When `$user = ['phone' => null];`, `isset($user['phone'])` returns `true`.",
            False,
            "`isset` returns `false` if the key is missing OR its value is `null`; use `array_key_exists('phone', $user)` to detect existing `null` keys.",
        ),
        Q(
            "mcq",
            "What happens to array indexes after running `$evens = array_filter([1, 2, 3, 4], fn($n) => $n % 2 === 0);`?",
            1,
            "`array_filter` preserves original keys (`[1 => 2, 3 => 4]`); wrap with `array_values(...)` if sequential `0, 1` list keys are needed (e.g. for JSON arrays).",
            options=[
                "Keys reset to [0, 1]",
                "Original keys [1, 3] are preserved",
                "It sorts values ascending",
                "It throws a Warning",
            ],
        ),
        Q(
            "short",
            "Which single PHP function turns a list of `['id' => 7, 'name' => 'Asha']` records into an associative lookup map keyed by `'id'`?",
            "`array_column($records, null, 'id')` indexes all rows by `'id'` cleanly in one call.",
            "Passing `null` as the second argument preserves the entire row array as the map value.",
        ),
        Q(
            "output",
            "What does `json_encode(array_filter(['a', 'b', 'c'], fn($x) => $x !== 'a'))` produce without `array_values`?",
            "`{\"1\":\"b\",\"2\":\"c\"}` — a JSON object instead of a JSON array, because key `0` was removed!",
            "Always wrap filtered lists in `array_values(...)` before encoding to JSON arrays!",
        ),
    ],
)

ASSIGN = L(
    "Assignment: Inventory Analytics & JSON Index Builder",
    50,
    r"""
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
""",
    after=r"""
## Submission checklist

Before you submit, run your pipeline on the sample data and on at least two inputs of your own: an empty list and a list with a duplicate or missing key. Check that each requirement is visible in the code, that the output keys and ordering match the brief exactly, and that no step changes the original input unexpectedly. Then read the reference solution only to compare design decisions: note one step it expresses differently from yours and decide which version is easier to read and why.
""",
    assignment=A(
        "Inventory analytics with PHP array pipelines",
        "Filter, sort, group, reduce, and index an inventory dataset using PHP array functions cleanly.",
        [
            "Enable `declare(strict_types=1);` and validate `array_is_list` on the filtered result.",
            "Sort filtered items by `stock * price` descending, then `sku` ascending using `usort` + `<=>`.",
            "Aggregate category valuation safely using `?? 0.0` and sort with `arsort`.",
            "Verify SKU lookup via `array_column($items, null, 'sku')` and grand total with `array_reduce`.",
        ],
        [
            ("Filtering & contiguous list reindexing", 25),
            ("Multi-key usort with spaceship operator", 25),
            ("Safe category aggregation & arsort", 25),
            ("array_column lookup & array_reduce total", 15),
            ("Clean output & zero warnings", 10),
        ],
        ["Remember `array_values(array_filter(...))` restores `array_is_list(...) === true`."],
        C(
            "Inventory analytics reference solution",
            r"""<?php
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
""",
            output=r"""
Sellable list contiguous? yes
  MN-02 (Displays): $1,200.00
  DK-04 (Peripherals): $750.00
  KB-01 (Peripherals): $750.00
Category totals:
  Peripherals => $1,500.00
  Displays => $1,200.00
Grand valuation: $2,700.00
Lookup DK-04 price: $125.00
""",
            explain=r"""
- Both inactive `OLD-9` and out-of-stock `MS-03` are excluded cleanly, and `array_values` ensures contiguous list keys (`array_is_list === true`).
""",
        ),
    ),
)

MODULE = MOD(
    "Arrays and Array Processing",
    "Indexed lists, associative maps, key safety, spread/destructuring, array_map/filter/reduce, array_column and usort.",
    [L1, L2],
    PRACTICE,
    QUIZ,
    ASSIGN,
    concepts_title="PHP array internals and pipelines",
    concepts_desc="Lists, associative dictionaries, safe lookup and functional processing.",
)
