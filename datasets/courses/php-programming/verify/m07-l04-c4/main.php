<?php
declare(strict_types=1);

function e(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

function search_params(array $get): array
{
    $q = trim((string) ($get['q'] ?? ''));
    $category = in_array($get['category'] ?? '', ['books', 'games', 'music'], true) ? $get['category'] : 'all';
    $page = filter_var($get['page'] ?? 1, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);
    $page = $page === false ? 1 : $page;
    $headline = $q === '' ? 'All items' : 'Results for "' . e($q) . '"';
    return compact('q', 'category', 'page', 'headline');
}

print_r(search_params(['q' => 'php <3', 'category' => 'books', 'page' => '3']));
print_r(search_params(['category' => 'weapons', 'page' => '-4']));
