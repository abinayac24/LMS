<?php
declare(strict_types=1);

function double(int $n): int
{
    return $n * 2;
}

echo double(21), "\n";

try {
    echo double("21"), "\n";
} catch (TypeError $e) {
    $message = strstr($e->getMessage(), ', called', true);
    echo "TypeError: ", $message, "\n";
}

echo double((int) "21"), "\n";
