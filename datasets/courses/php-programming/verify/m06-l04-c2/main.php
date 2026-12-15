<?php
declare(strict_types=1);

$sentence = "The quick brown fox jumps over the lazy dog the end";
$words = explode(" ", strtolower($sentence));
$counts = array_count_values($words);

foreach ($counts as $word => $n) {
    if ($n > 1) {
        echo "$word: $n\n";
    }
}

$longest = "";
foreach ($words as $word) {
    if (strlen($word) > strlen($longest)) {
        $longest = $word;
    }
}
echo "Longest word: $longest (" . strlen($longest) . " letters)\n";
