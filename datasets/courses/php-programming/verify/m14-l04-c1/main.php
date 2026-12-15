<?php
declare(strict_types=1);

$db = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$db->exec('CREATE TABLE accounts (id INTEGER PRIMARY KEY, username TEXT NOT NULL, balance INTEGER NOT NULL)');
$db->exec("INSERT INTO accounts (username, balance) VALUES ('asha', 120), ('ben', 75), ('chen', 300)");

function find_unsafe(PDO $db, string $username): array
{
    $sql = "SELECT username, balance FROM accounts WHERE username = '$username'";
    echo "  SQL sent: $sql" . PHP_EOL;
    return $db->query($sql)->fetchAll();
}

function find_safe(PDO $db, string $username): array
{
    $stmt = $db->prepare('SELECT username, balance FROM accounts WHERE username = :username');
    $stmt->execute(['username' => $username]);
    return $stmt->fetchAll();
}

function list_accounts(PDO $db, string $sort): array
{
    $allowed = ['name' => 'username ASC', 'balance' => 'balance DESC'];
    $orderBy = $allowed[$sort] ?? $allowed['name'];
    return $db->query("SELECT username FROM accounts ORDER BY $orderBy")->fetchAll(PDO::FETCH_COLUMN);
}

$attack = "x' OR '1'='1";

$rows = find_unsafe($db, 'ben');
echo 'Unsafe, normal input: ' . count($rows) . ' row(s)' . PHP_EOL;
$rows = find_unsafe($db, $attack);
echo 'Unsafe, attack input: ' . count($rows) . ' row(s)' . PHP_EOL;

echo 'Safe, normal input: ' . count(find_safe($db, 'ben')) . ' row(s)' . PHP_EOL;
echo 'Safe, attack input: ' . count(find_safe($db, $attack)) . ' row(s)' . PHP_EOL;

echo 'Sorted by balance: ' . implode(', ', list_accounts($db, 'balance')) . PHP_EOL;
echo 'Malicious sort: ' . implode(', ', list_accounts($db, 'balance; DROP TABLE accounts')) . PHP_EOL;
echo 'Accounts left: ' . $db->query('SELECT COUNT(*) FROM accounts')->fetchColumn() . PHP_EOL;
