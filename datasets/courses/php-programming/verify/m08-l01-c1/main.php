<?php
declare(strict_types=1);

function set_cookie_header(string $name, string $value, array $o = []): string
{
    $parts = [rawurlencode($name) . '=' . rawurlencode($value)];
    if (isset($o['max_age'])) { $parts[] = 'Max-Age=' . $o['max_age']; }
    $parts[] = 'Path=' . ($o['path'] ?? '/');
    if ($o['secure'] ?? false) { $parts[] = 'Secure'; }
    if ($o['httponly'] ?? false) { $parts[] = 'HttpOnly'; }
    if (isset($o['samesite'])) { $parts[] = 'SameSite=' . $o['samesite']; }
    return 'Set-Cookie: ' . implode('; ', $parts);
}

function parse_cookie_header(string $header): array
{
    $cookies = [];
    foreach (explode(';', $header) as $pair) {
        [$k, $v] = array_pad(explode('=', trim($pair), 2), 2, '');
        if ($k !== '') { $cookies[rawurldecode($k)] = rawurldecode($v); }
    }
    return $cookies;
}

echo set_cookie_header('theme', 'dark mode', ['max_age' => 2592000, 'secure' => true, 'httponly' => true, 'samesite' => 'Lax']), "\n";
print_r(parse_cookie_header('theme=dark%20mode; lang=en; empty='));
