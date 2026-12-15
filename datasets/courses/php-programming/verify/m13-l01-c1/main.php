<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);

$pdo->exec('CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    price REAL NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0
)');
$affected = $pdo->exec("INSERT INTO products (name, price, stock) VALUES
    ('Pen', 1.50, 100), ('Notebook', 4.25, 40), ('Lamp', 22.00, 5)");
echo "inserted $affected rows, last id ", $pdo->lastInsertId(), "\n";

foreach ($pdo->query('SELECT id, name, price FROM products ORDER BY price DESC') as $row) {
    printf("%d %-9s %6.2f\n", $row['id'], $row['name'], $row['price']);
}
echo 'count: ', $pdo->query('SELECT COUNT(*) FROM products')->fetchColumn(), "\n";
