<?php
declare(strict_types=1);

function greeting(string $name): string
{
    return '<p>Hello ' . htmlspecialchars($name, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') . '</p>';
}

function safe_redirect(string $target, array $allowedHosts, string $fallback = '/'): string
{
    if ($target === '' || str_contains($target, '\\') || preg_match('/[\x00-\x1F]/', $target) === 1) {
        return $fallback;
    }
    if (str_starts_with($target, '/') && !str_starts_with($target, '//')) {
        return $target;                                      // local path
    }
    $host = parse_url($target, PHP_URL_HOST);
    $scheme = parse_url($target, PHP_URL_SCHEME);
    if ($scheme === 'https' && is_string($host) && in_array(strtolower($host), $allowedHosts, true)) {
        return $target;
    }
    return $fallback;
}

echo greeting('<script>alert(1)</script>'), "\n";
$hosts = ['school.example'];
foreach (['/dashboard', '//evil.example/x', 'https://school.example/a', 'https://evil.example/', 'javascript:alert(1)', "/ok\r\nSet-Cookie: x=1", '/\\evil.example'] as $t) {
    echo str_pad(json_encode($t), 40), safe_redirect($t, $hosts), "\n";
}
