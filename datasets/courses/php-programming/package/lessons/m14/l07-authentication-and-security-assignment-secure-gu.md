## Learning objectives

- Combine password hashing, sessions, CSRF protection, authorisation, prepared statements and escaping in one
  small application.

## The scenario

A community group wants a guestbook where members sign in and leave messages. Moderators may delete any
message; members may delete only their own. The organiser had a bad experience with a previous site that was
defaced through a script in a message, so security is the main acceptance criterion.

Request data is simulated: the session is an array passed by reference, and form posts are arrays. This lets
the program run on the command line and makes every rule testable.

## Assignment: Secure guestbook

Build a `Guestbook` class backed by PDO (SQLite in memory) that supports registration, login, posting and deleting messages and rendering the message list as HTML. Then write a script that demonstrates every rule with simulated requests, including attacks that must fail.

### Requirements

1. Tables `users` (id, name UNIQUE, password_hash, role `member`|`moderator`) and `messages` (id, user_id, body).
2. `register(name, password, role)` stores `password_hash()`; names are 3-20 characters of `[a-z0-9_]`, passwords at least 10 characters.
3. `login(array &$session, name, password)` verifies with `password_verify()`, uses one generic failure message and replaces the session (simulating `session_regenerate_id(true)`) with the user id and a new CSRF token.
4. `post(array $session, array $form)` and `delete(array $session, array $form)` require a logged-in session and a valid CSRF token compared with `hash_equals()`.
5. Messages are 1-500 characters; deleting is allowed for the author or a moderator, otherwise `403`.
6. All SQL uses prepared statements; `render()` escapes every user value with `htmlspecialchars(..., ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8')`.
7. The demo prints the outcome of: two registrations, a failed and a successful login, a post containing `<script>`, a post without a token, a member deleting someone else's message, a moderator deleting it, and the final HTML.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Passwords hashed and verified correctly, generic login failure message | 15 |
| Session replaced at login, CSRF token generated and checked with hash_equals() | 20 |
| Authorisation: logged-in check and ownership/moderator rule for delete | 20 |
| Prepared statements for every query, no SQL built from input | 15 |
| Output escaping in render() for all user data | 15 |
| Validation of names, passwords and message length with clear messages | 10 |
| Readable code and a demo that shows each rule | 5 |

### Hints

- Return short status strings such as `201 created` or `403 forbidden` from each method; they make the demo easy to read.
- Keep a private `requireUser(array $session, array $form): ?int` helper that checks both login and CSRF token.
- Generate the CSRF token with `bin2hex(random_bytes(32))` and never print it.
- Use `fetchAll(PDO::FETCH_ASSOC)` with a `JOIN` to load messages together with author names.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Secure guestbook

```php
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
```

Expected output:

```text
register lena: 201 registered
register omar (moderator): 201 registered
register lena again: 409 name taken
register bad name: 422 invalid name
lena wrong password: 401 invalid name or password
lena login: 200 logged in
omar login: 200 logged in
lena posts: 201 message #1
omar posts: 201 message #2
forged post (no token): 403 forbidden
empty post: 422 message must be 1-500 characters
lena deletes #2: 403 not your message
lena uses omar token: 403 forbidden
omar deletes #9: 404 not found
omar deletes #1: 200 deleted
lena posts again: 201 message #3
<ul>
  <li>#2 <strong>omar</strong>: Meeting on Friday, don&#039;t forget.</li>
  <li>#3 <strong>lena</strong>: Sorry, plain text only now.</li>
</ul>
```

- `INSERT OR IGNORE` (SQLite syntax) plus `rowCount()` turns the `UNIQUE` constraint into a `409` answer
  without a race between a SELECT and an INSERT. With MySQL you would catch the duplicate-key `PDOException`.
- `login()` replaces the whole session array, which is what `session_regenerate_id(true)` plus a fresh
  `$_SESSION` achieve in a real request, and creates the CSRF token.
- `requireUser()` checks login state and the token in one place, so `post()` and `delete()` cannot forget either.
  Lena sending Omar's token fails because it does not match her session.
- `delete()` loads the message's owner and the caller's role with one prepared query; a missing message is a
  `404`, someone else's message a `403` unless the caller is a moderator.
- `render()` escapes names and bodies. Message #1 (with the script) was deleted by the moderator; the apostrophe
  in message #2 shows the escaping (`&#039;`).
