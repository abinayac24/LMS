<?php
declare(strict_types=1);

function e(string $s): string
{
    return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function render_comments(array $comments): string
{
    $out = "<ul>\n";
    foreach ($comments as $c) {
        $out .= '  <li><strong>' . e($c['author']) . '</strong>: ' . e($c['text']) . "</li>\n";
    }
    return $out . "</ul>\n";
}

echo render_comments([
    ['author' => 'Asha', 'text' => 'Great article!'],
    ['author' => '<img src=x onerror=steal()>', 'text' => 'I <3 PHP & XSS tests'],
]);
