<?php
declare(strict_types=1);

final class AuthService
{
    private const MAX_FAILURES = 3;
    private const MIN_LENGTH = 10;

    public function __construct(private PDO $db)
    {
    }

    public function register(string $email, string $password): string
    {
        $email = strtolower(trim($email));
        if (filter_var($email, FILTER_VALIDATE_EMAIL) === false) {
            return 'invalid email';
        }
        if (strlen($password) < self::MIN_LENGTH) {
            return 'password too short';
        }
        $check = $this->db->prepare('SELECT 1 FROM users WHERE email = ?');
        $check->execute([$email]);
        if ($check->fetchColumn() !== false) {
            return 'email already registered';
        }
        $insert = $this->db->prepare('INSERT INTO users (email, password_hash) VALUES (?, ?)');
        $insert->execute([$email, password_hash($password, PASSWORD_DEFAULT)]);
        return 'registered user #' . $this->db->lastInsertId();
    }

    public function login(string $email, string $password): string
    {
        $stmt = $this->db->prepare('SELECT id, password_hash, failed_logins FROM users WHERE email = ?');
        $stmt->execute([strtolower(trim($email))]);
        $user = $stmt->fetch(PDO::FETCH_ASSOC);

        if ($user === false) {
            return 'invalid email or password';
        }
        if ((int) $user['failed_logins'] >= self::MAX_FAILURES) {
            return 'account locked, reset your password';
        }
        if (!password_verify($password, $user['password_hash'])) {
            $this->db->prepare('UPDATE users SET failed_logins = failed_logins + 1 WHERE id = ?')
                ->execute([$user['id']]);
            return 'invalid email or password';
        }
        $this->db->prepare('UPDATE users SET failed_logins = 0 WHERE id = ?')->execute([$user['id']]);
        return 'welcome, user #' . $user['id'];
    }
}

$db = new PDO('sqlite::memory:');
$db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
$db->exec('CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    failed_logins INTEGER NOT NULL DEFAULT 0
)');

$auth = new AuthService($db);
echo 'register: ' . $auth->register('Asha@Example.com', 'long-enough-pw') . PHP_EOL;
echo 'register: ' . $auth->register('asha@example.com', 'another-password') . PHP_EOL;
echo 'register: ' . $auth->register('not-an-email', 'long-enough-pw') . PHP_EOL;
echo 'register: ' . $auth->register('ben@example.com', 'short') . PHP_EOL;

echo 'login: ' . $auth->login(' ASHA@example.com ', 'long-enough-pw') . PHP_EOL;
echo 'login: ' . $auth->login('nobody@example.com', 'whatever-123') . PHP_EOL;
for ($attempt = 1; $attempt <= 3; $attempt++) {
    echo "wrong guess $attempt: " . $auth->login('asha@example.com', "guess-$attempt") . PHP_EOL;
}
echo 'correct after lock: ' . $auth->login('asha@example.com', 'long-enough-pw') . PHP_EOL;
