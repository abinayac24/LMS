<?php
declare(strict_types=1);

/** @return list<string> */
function validate_login(array $post): array
{
    $errors = [];
    $user = (string) ($post['username'] ?? '');
    $pass = (string) ($post['password'] ?? '');
    if (preg_match('/^[A-Za-z0-9]{3,20}$/', $user) !== 1) {
        $errors[] = 'Username must be 3-20 letters or digits.';
    }
    if (mb_strlen($pass) < 8) {
        $errors[] = 'Password must be at least 8 characters.';
    }
    return $errors;
}

function parse_quantity(mixed $raw): ?int
{
    $n = filter_var($raw, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 99]]);
    return $n === false ? null : $n;
}

print_r(validate_login(['username' => 'ab', 'password' => 'short']));
print_r(validate_login(['username' => 'asha99', 'password' => 'long-enough']));
var_dump(parse_quantity('12'), parse_quantity(0), parse_quantity('100'), parse_quantity('7x'));
