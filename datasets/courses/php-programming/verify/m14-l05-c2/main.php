<?php
declare(strict_types=1);

function e(string $value): string
{
    return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function author_html(string $author, string $website): string
{
    $scheme = strtolower((string) parse_url($website, PHP_URL_SCHEME));
    if (in_array($scheme, ['http', 'https'], true)) {
        return '<a href="' . e($website) . '" rel="nofollow">' . e($author) . '</a>';
    }
    return e($author);
}

$comments = [
    ['author' => 'Mira', 'website' => 'https://mira.example', 'text' => "Great post!\nThanks."],
    ['author' => '<b>Max</b>', 'website' => 'javascript:alert(1)', 'text' => 'I <3 PHP & SQL'],
];

echo '<ul>' . PHP_EOL;
foreach ($comments as $c) {
    echo '  <li>' . author_html($c['author'], $c['website']) . ': '
        . str_replace("\n", '', nl2br(e($c['text']))) . '</li>' . PHP_EOL;
}
echo '</ul>' . PHP_EOL;
