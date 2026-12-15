<?php
declare(strict_types=1);

$a = 17;
$b = 5;
echo "$a + $b = ", $a + $b, "\n";
echo "$a - $b = ", $a - $b, "\n";
echo "$a * $b = ", $a * $b, "\n";
echo "$a / $b = ", $a / $b, "\n";
echo "$a % $b = ", $a % $b, "\n";
echo "$a ** $b = ", $a ** $b, "\n";
echo "intdiv($a, $b) = ", intdiv($a, $b), "\n";
echo "-17 % 5 = ", -17 % 5, "\n";

$count = 10;
$count += 5;
$count -= 3;
$count *= 2;
$count /= 4;
echo "count = $count\n";

$message = "Hi";
$message .= " there";
echo $message, "\n";

$i = 5;
echo $i++, " then ", $i, "\n";
echo ++$i, "\n";
