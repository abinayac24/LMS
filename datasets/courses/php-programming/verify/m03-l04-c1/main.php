<?php
declare(strict_types=1);

for ($n = 1; $n <= 15; $n++) {
    echo match (true) {
        $n % 15 === 0 => "FizzBuzz",
        $n % 3 === 0 => "Fizz",
        $n % 5 === 0 => "Buzz",
        default => (string) $n,
    }, "\n";
}
