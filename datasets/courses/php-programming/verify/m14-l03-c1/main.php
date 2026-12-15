<?php
declare(strict_types=1);

function e(string $value): string
{
    return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function safe_url(string $url): string
{
    $scheme = strtolower((string) parse_url($url, PHP_URL_SCHEME));
    return in_array($scheme, ['http', 'https'], true) ? $url : '#';
}

$comment = '<script>alert("hacked")</script>';
$name = "O'Brien & Sons";
$attribute = '" onmouseover="alert(1)';
$search = 'fish & chips';
$note = '</script><b>bold</b>';

echo '<p>' . e($comment) . '</p>' . PHP_EOL;
echo '<p>' . e($name) . '</p>' . PHP_EOL;
echo '<input value="' . e($attribute) . '">' . PHP_EOL;
echo '<a href="/search?q=' . e(rawurlencode($search)) . '">search</a>' . PHP_EOL;
echo '<script>const data = '
    . json_encode(['note' => $note], JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT)
    . ';</script>' . PHP_EOL;
echo '<a href="' . e(safe_url('https://example.com/docs?a=1&b=2')) . '">docs</a>' . PHP_EOL;
echo '<a href="' . e(safe_url('JavaScript:alert(1)')) . '">profile</a>' . PHP_EOL;
