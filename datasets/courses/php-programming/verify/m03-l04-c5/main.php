<?php
declare(strict_types=1);

$amount = 2780;
$notes = [2000, 500, 200, 100, 50, 20, 10];

if ($amount <= 0 || $amount % 10 !== 0) {
    echo "Error: amount must be a positive multiple of 10\n";
} else {
    echo "Dispensing $amount:\n";
    $remaining = $amount;
    $noteCount = 0;
    foreach ($notes as $note) {
        if ($remaining < $note) {
            continue;
        }
        $howMany = intdiv($remaining, $note);
        $remaining -= $howMany * $note;
        $noteCount += $howMany;
        echo "  $note x $howMany\n";
    }
    echo "Notes used: $noteCount\n";
}
