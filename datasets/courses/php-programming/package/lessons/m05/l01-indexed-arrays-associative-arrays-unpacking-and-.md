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

#### Example: Lists, associative arrays, spread merging, destructuring and key checks

```php
<?php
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
```

Expected output:

```text
Host=localhost Port=6432 Timeout=30
isset('note'): false
key_exists('note'): true
Destructured: localhost:6432
Reindexed list? yes: a, c
```

- `[...$base, ...$override]` merges associative keys cleanly so later keys (`port => 6432`) override earlier ones.
- `unset($items[1])` turns `['a', 'b', 'c']` into `[0 => 'a', 2 => 'c']`; `array_values($items)` restores contiguous list indexes `[0, 1]`.
