<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec('CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL)');
$pdo->exec("INSERT INTO users (email) VALUES ('asha@example.com')");

foreach (["INSERT INTO users (email) VALUES ('asha@example.com')", 'SELECT * FROM missing_table', "INSERT INTO users (email) VALUES (NULL)"] as $sql) {
    try {
        $pdo->exec($sql);
    } catch (PDOException $e) {
        echo get_class($e), ' [', $e->getCode(), ']: ', $e->getMessage(), "\n";
    }
}
