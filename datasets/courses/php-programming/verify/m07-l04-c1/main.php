<?php
declare(strict_types=1);

function e(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

function greeting(array $get): string
{
    $name = trim((string) ($get['name'] ?? ''));
    return 'Hello, ' . ($name === '' ? 'guest' : e($name)) . '!';
}

function is_checked(array $post, string $field): bool
{
    return isset($post[$field]);
}

echo greeting([]), "\n", greeting(['name' => ' <b>Eve</b> ']), "\n";
var_dump(is_checked(['news' => 'on'], 'news'), is_checked([], 'news'));
