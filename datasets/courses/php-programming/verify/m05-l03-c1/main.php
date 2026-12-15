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
