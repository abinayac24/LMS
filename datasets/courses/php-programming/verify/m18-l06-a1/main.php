<?php
declare(strict_types=1);

/*
 * Findings
 * 1 SQL injection (search)      high    concatenated $_GET['q']             -> prepared statement + escaped LIKE
 * 2 SQL injection (delete)      high    concatenated $_GET['delete']        -> prepared statement, integer id
 * 3 Stored/reflected XSS        high    raw title/body in HTML              -> htmlspecialchars
 * 4 CSRF / unsafe method        high    state change through GET            -> POST + CSRF token
 * 5 Broken access control       high    anyone can delete any note          -> ownership check
 * 6 Weak password storage       high    md5 without salt                    -> password_hash
 * 7 File inclusion              critical include of user-chosen path        -> allow list
 * 8 Missing validation          medium  email/password not validated        -> validation rules
 */

final class NotesApp
{
    private const PAGES = ['home' => 'home.php', 'about' => 'about.php'];

    public function __construct(private PDO $pdo) {}

    public function search(string $q): array
    {
        $stmt = $this->pdo->prepare("SELECT id, title FROM notes WHERE title LIKE :t ESCAPE '\\' ORDER BY id");
        $stmt->execute([':t' => '%' . addcslashes($q, '%_\\') . '%']);
        return $stmt->fetchAll(PDO::FETCH_ASSOC);
    }

    public function render(array $rows): string
    {
        return implode('', array_map(fn ($r) => '<h2>' . htmlspecialchars($r['title'], ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') . '</h2>', $rows));
    }

    public function delete(array $user, string $method, string $csrf, string $token, int $id): string
    {
        if ($method !== 'POST') { return '405'; }
        if (!hash_equals($token, $csrf)) { return '403 csrf'; }
        $stmt = $this->pdo->prepare('SELECT owner_id FROM notes WHERE id = ?');
        $stmt->execute([$id]);
        $owner = $stmt->fetchColumn();
        if ($owner === false || ((int) $owner !== $user['id'] && $user['role'] !== 'admin')) { return '404'; }
        $this->pdo->prepare('DELETE FROM notes WHERE id = ?')->execute([$id]);
        return '204';
    }

    public function register(string $email, string $password): string
    {
        if (!filter_var($email, FILTER_VALIDATE_EMAIL)) { return '422 email'; }
        if (strlen($password) < 10) { return '422 password'; }
        $this->pdo->prepare('INSERT INTO users (email, password_hash) VALUES (?, ?)')->execute([strtolower($email), password_hash($password, PASSWORD_DEFAULT)]);
        return '201';
    }

    public function page(string $key): string
    {
        return self::PAGES[$key] ?? self::PAGES['home'];
    }
}

$pdo = new PDO('sqlite::memory:', options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec("CREATE TABLE notes (id INTEGER PRIMARY KEY, owner_id INTEGER, title TEXT, body TEXT);
    CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT UNIQUE, password_hash TEXT);
    INSERT INTO notes (owner_id, title, body) VALUES (1, 'Shopping <b>list</b>', 'milk'), (2, '100% done', 'secret'), (1, 'Ideas', 'x');");
$app = new NotesApp($pdo);
$user = ['id' => 1, 'role' => 'user'];
$csrf = bin2hex(random_bytes(8));

$passed = 0; $failed = 0;
$check = function (string $name, bool $cond) use (&$passed, &$failed): void {
    $cond ? $passed++ : $failed++;
    echo ($cond ? 'PASS ' : 'FAIL '), $name, "\n";
};

$check('injection string finds nothing', $app->search("x' OR '1'='1") === []);
$check('literal percent is matched, not a wildcard', count($app->search('%')) === 1);
$check('XSS is encoded', str_contains($app->render($app->search('Shopping')), '&lt;b&gt;list&lt;/b&gt;'));
$check('GET delete refused', $app->delete($user, 'GET', $csrf, $csrf, 1) === '405');
$check('missing CSRF token refused', $app->delete($user, 'POST', '', $csrf, 1) === '403 csrf');
$check('foreign note looks missing', $app->delete($user, 'POST', $csrf, $csrf, 2) === '404');
$check('own note deleted', $app->delete($user, 'POST', $csrf, $csrf, 1) === '204');
$check('weak password refused', $app->register('a@school.test', 'short') === '422 password');
$check('password stored hashed', $app->register('a@school.test', 'long-enough-pass') === '201' && str_starts_with((string) $pdo->query('SELECT password_hash FROM users')->fetchColumn(), '$'));
$check('include path is allow-listed', $app->page('../../etc/passwd') === 'home.php' && $app->page('about') === 'about.php');
echo "passed: $passed, failed: $failed\n";
