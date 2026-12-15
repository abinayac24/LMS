<?php
declare(strict_types=1);

const SECRET = 'change-me-in-production-use-a-long-random-key';

function sign(string $value): string
{
    return $value . '.' . hash_hmac('sha256', $value, SECRET);
}

function verify(string $signed): ?string
{
    $pos = strrpos($signed, '.');
    if ($pos === false) { return null; }
    $value = substr($signed, 0, $pos);
    $mac = substr($signed, $pos + 1);
    return hash_equals(hash_hmac('sha256', $value, SECRET), $mac) ? $value : null;
}

$cookie = sign('lang=hi');
echo $cookie, "\n";
var_dump(verify($cookie));
var_dump(verify(str_replace('hi', 'en', $cookie)));   // edited by the user
var_dump(verify('no-signature'));
