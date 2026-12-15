<?php
declare(strict_types=1);

final class Guestbook
{
    public function __construct(private PDO $db)
    {
        $db->exec('CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,
                   password_hash TEXT NOT NULL, role TEXT NOT NULL)');
        $db->exec('CREATE TABLE messages (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, body TEXT NOT NULL)');
    }

    public function register(string $name, string $password, string $role = 'member'): string
    {
        if (preg_match('/^[a-z0-9_]{3,20}$/', $name) !== 1) {
            return '422 invalid name';
        }
        if (strlen($password) < 10) {
            return '422 password too short';
        }
        if (!in_array($role, ['member', 'moderator'], true)) {
            return '422 invalid role';
        }
        $stmt = $this->db->prepare('INSERT OR IGNORE INTO users (name, password_hash, role) VALUES (?, ?, ?)');
        $stmt->execute([$name, password_hash($password, PASSWORD_DEFAULT), $role]);
        return $stmt->rowCount() === 1 ? '201 registered' : '409 name taken';
    }

    public function login(array &$session, string $name, string $password): string
    {
        $stmt = $this->db->prepare('SELECT id, password_hash FROM users WHERE name = ?');
        $stmt->execute([$name]);
        $user = $stmt->fetch(PDO::FETCH_ASSOC);
        if ($user === false || !password_verify($password, $user['password_hash'])) {
            return '401 invalid name or password';
        }
        $session = ['user_id' => (int) $user['id'], 'csrf' => bin2hex(random_bytes(32))];
        return '200 logged in';
    }

    private function requireUser(array $session, array $form): ?int
    {
        $token = $form['csrf'] ?? null;
        if (!isset($session['user_id'], $session['csrf']) || !is_string($token)
            || !hash_equals($session['csrf'], $token)) {
            return null;
        }
        return $session['user_id'];
    }

    public function post(array $session, array $form): string
    {
        $userId = $this->requireUser($session, $form);
        if ($userId === null) {
            return '403 forbidden';
        }
        $body = trim((string) ($form['body'] ?? ''));
        if ($body === '' || mb_strlen($body) > 500) {
            return '422 message must be 1-500 characters';
        }
        $this->db->prepare('INSERT INTO messages (user_id, body) VALUES (?, ?)')->execute([$userId, $body]);
        return '201 message #' . $this->db->lastInsertId();
    }

    public function delete(array $session, array $form): string
    {
        $userId = $this->requireUser($session, $form);
        if ($userId === null) {
            return '403 forbidden';
        }
        $stmt = $this->db->prepare('SELECT m.user_id, u.role FROM messages m, users u WHERE m.id = ? AND u.id = ?');
        $stmt->execute([(int) ($form['id'] ?? 0), $userId]);
        $row = $stmt->fetch(PDO::FETCH_ASSOC);
        if ($row === false) {
            return '404 not found';
        }
        if ((int) $row['user_id'] !== $userId && $row['role'] !== 'moderator') {
            return '403 not your message';
        }
        $this->db->prepare('DELETE FROM messages WHERE id = ?')->execute([(int) $form['id']]);
        return '200 deleted';
    }

    public function render(): string
    {
        $rows = $this->db->query('SELECT m.id, u.name, m.body FROM messages m JOIN users u ON u.id = m.user_id
                                  ORDER BY m.id')->fetchAll(PDO::FETCH_ASSOC);
        $html = "<ul>\n";
        foreach ($rows as $row) {
            $html .= '  <li>#' . $row['id'] . ' <strong>' . self::e($row['name']) . '</strong>: '
                . self::e($row['body']) . "</li>\n";
        }
        return $html . '</ul>';
    }

    private static function e(string $value): string
    {
        return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
    }
}

$db = new PDO('sqlite::memory:', null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$book = new Guestbook($db);

echo 'register lena: ' . $book->register('lena', 'garden-path-12') . PHP_EOL;
echo 'register omar (moderator): ' . $book->register('omar', 'harbour-light-9', 'moderator') . PHP_EOL;
echo 'register lena again: ' . $book->register('lena', 'another-pass-1') . PHP_EOL;
echo 'register bad name: ' . $book->register('Lena!', 'garden-path-12') . PHP_EOL;

$lena = [];
echo 'lena wrong password: ' . $book->login($lena, 'lena', 'garden-path-13') . PHP_EOL;
echo 'lena login: ' . $book->login($lena, 'lena', 'garden-path-12') . PHP_EOL;
$omar = [];
echo 'omar login: ' . $book->login($omar, 'omar', 'harbour-light-9') . PHP_EOL;

echo 'lena posts: ' . $book->post($lena, ['csrf' => $lena['csrf'], 'body' => 'Hello <script>alert(1)</script> & welcome!']) . PHP_EOL;
echo 'omar posts: ' . $book->post($omar, ['csrf' => $omar['csrf'], 'body' => "Meeting on Friday, don't forget."]) . PHP_EOL;
echo 'forged post (no token): ' . $book->post($lena, ['body' => 'Buy cheap pills']) . PHP_EOL;
echo 'empty post: ' . $book->post($lena, ['csrf' => $lena['csrf'], 'body' => '   ']) . PHP_EOL;
echo 'lena deletes #2: ' . $book->delete($lena, ['csrf' => $lena['csrf'], 'id' => '2']) . PHP_EOL;
echo 'lena uses omar token: ' . $book->delete($lena, ['csrf' => $omar['csrf'], 'id' => '1']) . PHP_EOL;
echo 'omar deletes #9: ' . $book->delete($omar, ['csrf' => $omar['csrf'], 'id' => '9']) . PHP_EOL;
echo 'omar deletes #1: ' . $book->delete($omar, ['csrf' => $omar['csrf'], 'id' => '1']) . PHP_EOL;
echo 'lena posts again: ' . $book->post($lena, ['csrf' => $lena['csrf'], 'body' => 'Sorry, plain text only now.']) . PHP_EOL;
echo $book->render() . PHP_EOL;
