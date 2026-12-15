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
