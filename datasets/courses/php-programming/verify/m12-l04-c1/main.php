<?php
declare(strict_types=1);

function safe_divide(float $a, float $b): float
{
    if ($b == 0.0) {
        throw new DivisionByZeroError('Cannot divide by zero');
    }
    return $a / $b;
}

function parse_age(string $s): int
{
    $age = filter_var($s, FILTER_VALIDATE_INT, ['options' => ['min_range' => 0, 'max_range' => 150]]);
    if ($age === false) {
        throw new InvalidArgumentException("'$s' is not an age from 0 to 150");
    }
    return $age;
}

try {
    echo safe_divide(9, 3), "\n";
    echo safe_divide(1, 0), "\n";
} catch (DivisionByZeroError $e) {
    echo 'friendly message: ', $e->getMessage(), "\n";
}
foreach (['42', '0', '-3', '200', 'abc', ''] as $s) {
    try {
        echo parse_age($s), "\n";
    } catch (InvalidArgumentException $e) {
        echo $e->getMessage(), "\n";
    }
}
