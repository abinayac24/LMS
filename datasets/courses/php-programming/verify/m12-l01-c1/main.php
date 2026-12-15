<?php
declare(strict_types=1);

function divide(int $a, int $b): float
{
    if ($b === 0) {
        throw new InvalidArgumentException('Divisor must not be zero');
    }
    return $a / $b;
}

function attempt(int $a, int $b): void
{
    try {
        echo 'result: ' . divide($a, $b) . "\n";
    } catch (InvalidArgumentException $e) {
        echo 'caught: ', $e->getMessage(), "\n";
    } finally {
        echo "finished $a / $b\n";
    }
}

attempt(10, 4);
attempt(1, 0);

try {
    echo intdiv(1, 0);
} catch (DivisionByZeroError $e) {
    echo get_class($e), ': ', $e->getMessage(), "\n";
}
try {
    strlen();
} catch (ArgumentCountError $e) {
    echo get_class($e), ': ', $e->getMessage(), "\n";
}
