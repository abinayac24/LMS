<?php
declare(strict_types=1);

function e(string $value): string
{
    return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function login(PDO $pdo, array &$session, array $post): string
{
    $stmt = $pdo->prepare('SELECT id, name, password_hash FROM users WHERE email = :email');
    $stmt->execute(['email' => strtolower(trim((string) ($post['email'] ?? '')))]);
    $row = $stmt->fetch(PDO::FETCH_ASSOC);

    if ($row === false || !password_verify((string) ($post['password'] ?? ''), $row['password_hash'])) {
        return 'Invalid email or password.';
    }
    // In a web request: session_regenerate_id(true); here we simulate a new session array.
    $session = ['user_id' => $row['id']];
    return 'Welcome back, ' . e($row['name']);
}

$pdo = new PDO('sqlite::memory:', null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec('CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT UNIQUE, name TEXT, password_hash TEXT)');
$insert = $pdo->prepare('INSERT INTO users (email, name, password_hash) VALUES (?, ?, ?)');
$insert->execute(['kim@example.com', 'Kim <Admin>', password_hash('river-stone-42', PASSWORD_DEFAULT)]);

$session = ['user_id' => null, 'planted_by' => 'attacker'];
echo login($pdo, $session, ['email' => 'kim@example.com', 'password' => 'river-stone-42']) . PHP_EOL;
echo 'Session now: ' . json_encode($session) . PHP_EOL;
echo login($pdo, $session, ['email' => "' OR '1'='1", 'password' => 'x']) . PHP_EOL;
echo login($pdo, $session, ['email' => '<script>@x.com', 'password' => 'x']) . PHP_EOL;
