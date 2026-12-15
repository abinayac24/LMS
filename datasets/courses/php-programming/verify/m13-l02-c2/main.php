<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT, price REAL, qty INTEGER)');

$insert = $pdo->prepare('INSERT INTO items (name, price, qty) VALUES (:name, :price, :qty)');
foreach ([['Pen', 1.5, 100], ['Book', 12.0, 20], ['Lamp', 22.0, 5], ['Bag', 30.0, 8]] as [$n, $p, $q]) {
    $insert->execute(['name' => $n, 'price' => $p, 'qty' => $q]);
}

$cheap = $pdo->prepare('SELECT name FROM items WHERE price < ? AND qty > ? ORDER BY name');
$cheap->execute([25, 6]);
echo implode(', ', $cheap->fetchAll(PDO::FETCH_COLUMN)), "\n";

$page = $pdo->prepare('SELECT name FROM items ORDER BY id LIMIT :limit OFFSET :offset');
$page->bindValue(':limit', 2, PDO::PARAM_INT);
$page->bindValue(':offset', 1, PDO::PARAM_INT);
$page->execute();
echo implode(', ', $page->fetchAll(PDO::FETCH_COLUMN)), "\n";

$update = $pdo->prepare('UPDATE items SET qty = qty - :n WHERE name = :name');
$update->execute(['n' => 3, 'name' => 'Lamp']);
echo 'rows changed: ', $update->rowCount(), "\n";
echo $pdo->query("SELECT qty FROM items WHERE name = 'Lamp'")->fetchColumn(), "\n";
