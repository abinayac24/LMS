<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, role TEXT);
    INSERT INTO users (email, role) VALUES ('asha@school.test', 'requester'), ('root@school.test', 'admin');");

function find_vulnerable(PDO $pdo, string $email): array
{
    return $pdo->query("SELECT email, role FROM users WHERE email = '$email'")->fetchAll(PDO::FETCH_ASSOC);
}

function find_safe(PDO $pdo, string $email): array
{
    $stmt = $pdo->prepare('SELECT email, role FROM users WHERE email = :email');
    $stmt->execute([':email' => $email]);
    return $stmt->fetchAll(PDO::FETCH_ASSOC);
}

$attack = "x' OR '1'='1";
echo 'normal, vulnerable: ', json_encode(find_vulnerable($pdo, 'asha@school.test')), "\n";
echo 'attack, vulnerable: ', count(find_vulnerable($pdo, $attack)), " rows leaked\n";
echo 'attack, safe: ', count(find_safe($pdo, $attack)), " rows\n";
echo 'normal, safe: ', json_encode(find_safe($pdo, 'asha@school.test')), "\n";
