## Learning objectives

- Audit a vulnerable code sample, classify each finding and implement a fix with a test.
- Write the audit findings in a way a project owner can act on.

## Context

You have been asked to review a small notes application before it goes live. The vulnerable version below mixes several problems that you have learned to recognise. Your deliverable has two parts: a findings table (location, category, impact, fix) and a corrected implementation with tests that prove each fix. The reference solution shows the corrected code and the checks.

## Assignment: Audit and fix a notes application

Review this vulnerable notes application and produce the audit and a fixed version.

```php
// 1. Search
$rows = $pdo->query("SELECT * FROM notes WHERE title LIKE '%" . $_GET['q'] . "%'")->fetchAll();
// 2. Output
foreach ($rows as $r) { echo "<h2>{$r['title']}</h2><p>{$r['body']}</p>"; }
// 3. Delete
if (isset($_GET['delete'])) { $pdo->exec("DELETE FROM notes WHERE id = " . $_GET['delete']); }
// 4. Register
$pdo->prepare('INSERT INTO users (email, password) VALUES (?, ?)')->execute([$_POST['email'], md5($_POST['password'])]);
// 5. Page include
include $_GET['page'] . '.php';
```

### Requirements

1. A findings table with at least eight findings (SQL injection x2, XSS, missing CSRF on a state-changing GET, missing authorisation on delete, weak password storage, file inclusion, missing validation), each with category, impact and fix.
2. A corrected search using a prepared statement and escaped LIKE wildcards.
3. Escaped output for titles and bodies.
4. A delete that uses POST, requires a CSRF token and checks that the note belongs to the user (or the user is an admin).
5. Registration that validates the email, requires a password of at least 10 characters and stores `password_hash`.
6. A page loader based on an allow list.
7. Automated checks (at least six) that prove the fixes, including an injection string, a foreign note id and a missing CSRF token.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Completeness and accuracy of the findings | 25 |
| Correct fixes for injection and XSS | 20 |
| Authorisation, CSRF and request method | 20 |
| Password storage and validation | 10 |
| File inclusion and allow lists | 10 |
| Tests and evidence | 15 |

### Hints

- Start with a table of inputs and sinks, then mark each unprotected path.
- Write each test first so it fails on the vulnerable code.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Audit and remediation reference solution

```php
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
```

Expected output:

```text
PASS injection string finds nothing
PASS literal percent is matched, not a wildcard
PASS XSS is encoded
PASS GET delete refused
PASS missing CSRF token refused
PASS foreign note looks missing
PASS own note deleted
PASS weak password refused
PASS password stored hashed
PASS include path is allow-listed
passed: 10, failed: 0
```

Every finding from the table has a check: the injection string and the literal percent sign test the search, the encoded markup tests the output, the three delete checks cover method, CSRF and ownership, and the last checks cover password storage and the include allow list.
