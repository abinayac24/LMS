<?php
declare(strict_types=1);

function read_theme(array $cookies): string
{
    return ($cookies['theme'] ?? '') === 'dark' ? 'dark' : 'light';
}

function visit_count(array &$session): int
{
    $session['visits'] = ($session['visits'] ?? 0) + 1;
    return $session['visits'];
}

echo read_theme(['theme' => 'dark']), ' ', read_theme(['theme' => 'x']), ' ', read_theme([]), "\n";
$s = [];
echo visit_count($s), visit_count($s), visit_count($s), "\n";
