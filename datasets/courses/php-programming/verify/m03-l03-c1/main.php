<?php
declare(strict_types=1);

$balance = 1000.0;
$years = 0;
while ($balance < 2000) {
    $balance *= 1.08;
    $years++;
}
echo "Doubled after $years years: ", number_format($balance, 2), "\n";

$attempt = 0;
do {
    $attempt++;
    echo "Attempt $attempt\n";
} while ($attempt < 3);

$n = 10;
do {
    echo "Runs once even though $n is not below 5\n";
} while ($n < 5);

$count = 0;
while ($count > 0) {
    echo "This line never prints\n";
}
echo "Done\n";
