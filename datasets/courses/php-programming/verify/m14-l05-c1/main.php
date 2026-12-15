<?php
declare(strict_types=1);

const COMMON_PASSWORDS = ['password', '123456', '12345678', 'qwerty', 'letmein', 'iloveyou', 'admin'];

function password_problems(string $password, string $username): array
{
    $problems = [];
    if (mb_strlen($password) < 12) {
        $problems[] = 'too short';
    }
    if (in_array(strtolower($password), COMMON_PASSWORDS, true)) {
        $problems[] = 'too common';
    }
    if ($username !== '' && stripos($password, $username) !== false) {
        $problems[] = 'contains the username';
    }
    return $problems;
}

$tests = [['password', 'ben'], ['Asha2024!asha', 'asha'], ['blue-river-lamp-7', 'chen']];
foreach ($tests as [$password, $username]) {
    $problems = password_problems($password, $username);
    echo str_pad($password, 18) . ($problems === [] ? 'ok' : implode(', ', $problems)) . PHP_EOL;
}
