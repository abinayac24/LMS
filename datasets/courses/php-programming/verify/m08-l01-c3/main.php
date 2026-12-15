<?php
declare(strict_types=1);

const ALLOWED_THEMES = ['light', 'dark'];

function theme_from_cookies(array $cookies): string
{
    $theme = $cookies['theme'] ?? 'light';
    return in_array($theme, ALLOWED_THEMES, true) ? $theme : 'light';
}

echo theme_from_cookies(['theme' => 'dark']), "\n";
echo theme_from_cookies([]), "\n";
echo theme_from_cookies(['theme' => '<script>']), "\n";
