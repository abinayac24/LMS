<?php
declare(strict_types=1);

$name = 'Zoë Åström';
echo 'strlen: ', strlen($name), ', mb_strlen: ', mb_strlen($name), "\n";

function digits_only(string $s): string
{
    return preg_replace('/\D+/', '', $s) ?? '';
}

echo digits_only('+91 (98765) 43-210'), "\n";
var_dump(filter_var('0', FILTER_VALIDATE_INT));
var_dump(filter_var('12abc', FILTER_VALIDATE_INT));
var_dump(filter_var('yes', FILTER_VALIDATE_BOOLEAN, FILTER_NULL_ON_FAILURE));
var_dump(filter_var('maybe', FILTER_VALIDATE_BOOLEAN, FILTER_NULL_ON_FAILURE));
