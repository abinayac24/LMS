<?php
declare(strict_types=1);

$temperatures = ["Mon" => 31, "Tue" => 35, "Wed" => -999, "Thu" => 29, "Fri" => 38, "Sat" => 41, "Sun" => 30];

$sum = 0;
$count = 0;
foreach ($temperatures as $day => $t) {
    if ($t === -999) {
        echo "$day: sensor error, skipped\n";
        continue;
    }
    if ($t >= 40) {
        echo "$day: heat alert at $t, stopping\n";
        break;
    }
    $sum += $t;
    $count++;
}
echo "Days averaged: $count\n";
echo "Average: ", round($sum / $count, 1), "\n";
