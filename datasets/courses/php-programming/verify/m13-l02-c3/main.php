<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT, price REAL)');
$pdo->exec("INSERT INTO books (title, price) VALUES ('Zen', 9.5), ('Alpha', 20), ('Moon', 15), ('Beta', 5)");

function list_books(PDO $pdo, string $sort, string $dir): array
{
    $columns = ['title' => 'title', 'price' => 'price'];
    $order = $columns[$sort] ?? 'title';                       // allow list, never the raw input
    $direction = strtolower($dir) === 'desc' ? 'DESC' : 'ASC';
    return $pdo->query("SELECT title FROM books ORDER BY $order $direction")->fetchAll(PDO::FETCH_COLUMN);
}

echo implode(',', list_books($pdo, 'price', 'desc')), "\n";
echo implode(',', list_books($pdo, 'price; DROP TABLE books', 'sideways')), "\n";

function books_by_ids(PDO $pdo, array $ids): array
{
    if ($ids === []) { return []; }
    $marks = implode(',', array_fill(0, count($ids), '?'));
    $stmt = $pdo->prepare("SELECT title FROM books WHERE id IN ($marks) ORDER BY id");
    $stmt->execute(array_values($ids));
    return $stmt->fetchAll(PDO::FETCH_COLUMN);
}
echo implode(',', books_by_ids($pdo, [1, 3, 4])), "\n";
var_dump(books_by_ids($pdo, []));
