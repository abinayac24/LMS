<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('PRAGMA foreign_keys = ON');
$pdo->exec('CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL)');
$pdo->exec('CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), total REAL NOT NULL)');
$pdo->exec("INSERT INTO customers (name) VALUES ('Asha'), ('Ravi'), ('Meera')");
$pdo->exec('INSERT INTO orders (customer_id, total) VALUES (1, 50), (1, 70.5), (2, 20)');

$rows = $pdo->query('SELECT c.name, COUNT(o.id) AS orders, COALESCE(SUM(o.total), 0) AS spent
                     FROM customers c LEFT JOIN orders o ON o.customer_id = c.id
                     GROUP BY c.id ORDER BY spent DESC')->fetchAll();
foreach ($rows as $r) {
    printf("%-6s %d orders, %.2f\n", $r['name'], $r['orders'], $r['spent']);
}

try {
    $pdo->exec('INSERT INTO orders (customer_id, total) VALUES (99, 5)');
} catch (PDOException $e) {
    echo 'blocked: ', $e->getMessage(), "\n";
}
