<?php
declare(strict_types=1);

final class UserRepository
{
    public function __construct(private PDO $pdo) {}

    public static function inMemory(): self
    {
        $pdo = new PDO('sqlite::memory:', null, null, [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        ]);
        $pdo->exec('CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1)');
        return new self($pdo);
    }

    public function add(string $email, string $name): int
    {
        $stmt = $this->pdo->prepare('INSERT INTO users (email, name) VALUES (:email, :name)');
        $stmt->execute(['email' => strtolower($email), 'name' => $name]);
        return (int) $this->pdo->lastInsertId();
    }

    public function findByEmail(string $email): ?array
    {
        $stmt = $this->pdo->prepare('SELECT id, email, name, active FROM users WHERE email = :email');
        $stmt->execute(['email' => strtolower($email)]);
        return $stmt->fetch() ?: null;
    }

    public function deactivate(int $id): bool
    {
        $stmt = $this->pdo->prepare('UPDATE users SET active = 0 WHERE id = :id');
        $stmt->execute(['id' => $id]);
        return $stmt->rowCount() === 1;
    }

    /** @return list<string> */
    public function activeNames(): array
    {
        return $this->pdo->query('SELECT name FROM users WHERE active = 1 ORDER BY name')->fetchAll(PDO::FETCH_COLUMN);
    }
}

$repo = UserRepository::inMemory();
$id = $repo->add('Asha@Example.com', 'Asha');
$repo->add('ravi@example.com', 'Ravi');
echo json_encode($repo->findByEmail('ASHA@example.com')), "\n";
var_dump($repo->findByEmail('nobody@example.com'));
var_dump($repo->deactivate($id), $repo->deactivate(999));
echo implode(',', $repo->activeNames()), "\n";
try {
    $repo->add('ravi@example.com', 'Duplicate');
} catch (PDOException $e) {
    echo "duplicate e-mail refused\n";
}
