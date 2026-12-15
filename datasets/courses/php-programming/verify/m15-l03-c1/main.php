<?php
declare(strict_types=1);

function paginate(array $items, array $query): array
{
    $perPage = min(max((int) ($query['per_page'] ?? 3), 1), 50);
    $page = max((int) ($query['page'] ?? 1), 1);
    $sortKeys = ['title', 'price'];
    $sort = in_array($query['sort'] ?? '', $sortKeys, true) ? $query['sort'] : 'title';
    $desc = ($query['dir'] ?? 'asc') === 'desc';

    usort($items, fn ($a, $b) => $desc ? $b[$sort] <=> $a[$sort] : $a[$sort] <=> $b[$sort]);
    $total = count($items);
    $slice = array_slice($items, ($page - 1) * $perPage, $perPage);

    return [
        'data' => array_column($slice, 'title'),
        'meta' => ['total' => $total, 'page' => $page, 'per_page' => $perPage, 'pages' => (int) ceil($total / $perPage)],
        'next' => $page * $perPage < $total ? '/books?page=' . ($page + 1) . '&per_page=' . $perPage : null,
    ];
}

$books = [
    ['title' => 'Alpha', 'price' => 30], ['title' => 'Delta', 'price' => 10], ['title' => 'Bravo', 'price' => 25],
    ['title' => 'Echo', 'price' => 15], ['title' => 'Charlie', 'price' => 40],
];
echo json_encode(paginate($books, ['per_page' => '2'])), "\n";
echo json_encode(paginate($books, ['per_page' => '2', 'page' => '3'])), "\n";
echo json_encode(paginate($books, ['sort' => 'price', 'dir' => 'desc', 'per_page' => '100'])), "\n";
echo json_encode(paginate($books, ['sort' => 'password; DROP TABLE x'])['data']), "\n";
