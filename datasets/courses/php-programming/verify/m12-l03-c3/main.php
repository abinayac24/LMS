<?php
declare(strict_types=1);

ini_set('zend.assertions', '1');
ini_set('assert.exception', '1');

function average(array $numbers): float
{
    assert($numbers !== [], 'average() needs at least one number');
    return array_sum($numbers) / count($numbers);
}

echo average([2, 4, 9]), "\n";
try {
    average([]);
} catch (AssertionError $e) {
    echo 'AssertionError: ', $e->getMessage(), "\n";
}

error_reporting(E_ALL);
ini_set('display_errors', '0');
ini_set('log_errors', '1');
echo 'display_errors=', var_export(ini_get('display_errors'), true), ' log_errors=', var_export(ini_get('log_errors'), true), "\n";
