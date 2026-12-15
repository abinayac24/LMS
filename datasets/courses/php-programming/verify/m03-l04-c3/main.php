<?php
declare(strict_types=1);

$primes = "";
for ($n = 2; $n <= 50; $n++) {
    $isPrime = true;
    for ($d = 2; $d * $d <= $n; $d++) {
        if ($n % $d === 0) {
            $isPrime = false;
            break;
        }
    }
    if ($isPrime) {
        $primes .= $n . " ";
    }
}
echo trim($primes), "\n";
