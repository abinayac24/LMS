<?php
declare(strict_types=1);

$number = 9071;
$rest = $number;
$sum = 0;
$digits = 0;
$reversed = 0;

while ($rest > 0) {
    $digit = $rest % 10;
    $sum += $digit;
    $digits++;
    $reversed = $reversed * 10 + $digit;
    $rest = intdiv($rest, 10);
}

echo "Number: $number\n";
echo "Sum of digits: $sum\n";
echo "Digit count: $digits\n";
echo "Reversed: $reversed\n";
