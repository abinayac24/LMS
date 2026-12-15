<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, password TEXT)');
$pdo->exec("INSERT INTO users (name, password) VALUES ('admin', 'x9f!secret'), ('asha', 'pass123')");

$name = "admin' --";            // attacker input
$pass = 'wrong';

$unsafe = "SELECT id, name FROM users WHERE name = '$name' AND password = '$pass'";
echo "SQL: $unsafe\n";
echo 'unsafe rows: ', count($pdo->query($unsafe)->fetchAll()), "\n";

$stmt = $pdo->prepare('SELECT id, name FROM users WHERE name = :name AND password = :password');
$stmt->execute(['name' => $name, 'password' => $pass]);
echo 'prepared rows: ', count($stmt->fetchAll()), "\n";
