## Learning objectives

- Apply password hashing, escaping, CSRF tokens and prepared statements in small, realistic programs.
- Recognise insecure code during review and explain the fix.

Work through the exercises in order. Each one says what to build and what the output should look like. Try it
yourself first; the solutions follow as complete programs. Request data is simulated with arrays, so every
solution runs from the command line.

## Exercise 1 (beginner): password policy checker

Write `password_problems(string $password, string $username): array` that returns a list of problems:

- shorter than 12 characters: `too short`,
- appears (case-insensitively) in a small list of common passwords: `too common`,
- contains the username (case-insensitively): `contains the username`.

Test it with `password`, `Asha2024!asha` (username `asha`) and `blue-river-lamp-7`.

## Exercise 2 (intermediate): render a comment wall safely

Given an array of comments with `author`, `website` and `text`, print an HTML list. Escape every value for its
context, link the author's name to their website only when it is an `http`/`https` URL, and turn line breaks in
the text into `<br>` **after** escaping (`nl2br(e($text))`).

## Exercise 3 (advanced): login throttling with a time window

Implement a `LoginThrottle` class that allows at most 3 failures per email within 300 seconds. The current time
is passed in as an integer, so the class is easy to test. Methods: `isBlocked(string $email, int $now): bool`,
`recordFailure(string $email, int $now): void`, `reset(string $email): void`. Failures older than the window must
stop counting.

## Exercise 4 (debugging): review this login script

The following code "works" in a demo, but has at least five security problems. Find them before reading on.

```php
<?php
$pdo = new PDO('mysql:host=localhost;dbname=app', 'root', 'Secret123');
$email = $_POST['email'];
$row = $pdo->query("SELECT * FROM users WHERE email = '$email'")->fetch();
if ($row && $row['password'] == md5($_POST['password'])) {
    $_SESSION['user'] = $row;
    echo "Welcome back, " . $row['name'];
} else {
    echo "No account for " . $_POST['email'];
}
```

Problems:

1. **Hard-coded root credentials** in the source: use a least-privilege account and read the password from the
   environment.
2. **SQL injection**: the email is pasted into the SQL. Use a prepared statement.
3. **MD5 password storage** and `==` comparison: use `password_hash()` / `password_verify()`.
4. **Session fixation**: no `session_regenerate_id(true)` after login; also `session_start()` is missing, and the
   whole row (including the hash) is stored in the session instead of the id.
5. **XSS**: `name` and the posted email are printed without escaping.
6. **User enumeration**: "No account for ..." reveals which emails exist.

The solution below is the corrected version, using SQLite so that it runs anywhere.

## Exercise 5 (real-world scenario): password reset tokens

Users who forget their password receive a link with a token. Build `PasswordResets` with `create(int $userId,
int $now): string` (returns the token to email), and `redeem(string $token, int $now): ?int` (returns the user id
once). Store only `hash('sha256', $token)` and an expiry 30 minutes ahead. A token can be used only once and
not after expiry.

#### Example: Solution 1: password policy checker

```php
<?php
declare(strict_types=1);

const COMMON_PASSWORDS = ['password', '123456', '12345678', 'qwerty', 'letmein', 'iloveyou', 'admin'];

function password_problems(string $password, string $username): array
{
    $problems = [];
    if (mb_strlen($password) < 12) {
        $problems[] = 'too short';
    }
    if (in_array(strtolower($password), COMMON_PASSWORDS, true)) {
        $problems[] = 'too common';
    }
    if ($username !== '' && stripos($password, $username) !== false) {
        $problems[] = 'contains the username';
    }
    return $problems;
}

$tests = [['password', 'ben'], ['Asha2024!asha', 'asha'], ['blue-river-lamp-7', 'chen']];
foreach ($tests as [$password, $username]) {
    $problems = password_problems($password, $username);
    echo str_pad($password, 18) . ($problems === [] ? 'ok' : implode(', ', $problems)) . PHP_EOL;
}
```

Expected output:

```text
password          too short, too common
Asha2024!asha     contains the username
blue-river-lamp-7 ok
```

- `mb_strlen()` counts characters rather than bytes, so passphrases with accented letters are measured fairly.
- `stripos()` searches case-insensitively and returns `false` when not found; compare with `!== false` because a
  match at position 0 returns `0`.
- `Asha2024!asha` is 13 characters, long enough, but contains `asha`.

#### Example: Solution 2: safe comment wall

```php
<?php
declare(strict_types=1);

function e(string $value): string
{
    return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function author_html(string $author, string $website): string
{
    $scheme = strtolower((string) parse_url($website, PHP_URL_SCHEME));
    if (in_array($scheme, ['http', 'https'], true)) {
        return '<a href="' . e($website) . '" rel="nofollow">' . e($author) . '</a>';
    }
    return e($author);
}

$comments = [
    ['author' => 'Mira', 'website' => 'https://mira.example', 'text' => "Great post!\nThanks."],
    ['author' => '<b>Max</b>', 'website' => 'javascript:alert(1)', 'text' => 'I <3 PHP & SQL'],
];

echo '<ul>' . PHP_EOL;
foreach ($comments as $c) {
    echo '  <li>' . author_html($c['author'], $c['website']) . ': '
        . str_replace("\n", '', nl2br(e($c['text']))) . '</li>' . PHP_EOL;
}
echo '</ul>' . PHP_EOL;
```

Expected output:

```text
<ul>
  <li><a href="https://mira.example" rel="nofollow">Mira</a>: Great post!<br />Thanks.</li>
  <li>&lt;b&gt;Max&lt;/b&gt;: I &lt;3 PHP &amp; SQL</li>
</ul>
```

- The text is escaped first and `nl2br()` runs afterwards, so the `<br />` it inserts is real HTML while
  everything the user typed stays text. The other order would escape the `<br />` too.
- `nl2br()` keeps the original newline after `<br />`; `str_replace()` removes it so each comment stays on
  one line of output.
- Max's `javascript:` website is ignored, and his name is shown escaped and without a link.
- `rel="nofollow"` tells search engines not to reward spam links in comments.

#### Example: Solution 3: login throttling with a time window

```php
<?php
declare(strict_types=1);

final class LoginThrottle
{
    /** @var array<string, list<int>> */
    private array $failures = [];

    public function __construct(private int $maxFailures = 3, private int $windowSeconds = 300)
    {
    }

    private function recent(string $email, int $now): array
    {
        $key = strtolower($email);
        $this->failures[$key] = array_values(array_filter(
            $this->failures[$key] ?? [],
            fn (int $t): bool => $t > $now - $this->windowSeconds
        ));
        return $this->failures[$key];
    }

    public function isBlocked(string $email, int $now): bool
    {
        return count($this->recent($email, $now)) >= $this->maxFailures;
    }

    public function recordFailure(string $email, int $now): void
    {
        $this->recent($email, $now);
        $this->failures[strtolower($email)][] = $now;
    }

    public function reset(string $email): void
    {
        unset($this->failures[strtolower($email)]);
    }
}

$throttle = new LoginThrottle();
foreach ([0, 10, 20] as $t) {
    $throttle->recordFailure('asha@example.com', $t);
}
$checks = [25, 299, 310, 330];
foreach ($checks as $t) {
    echo "t=$t blocked: " . var_export($throttle->isBlocked('ASHA@example.com', $t), true) . PHP_EOL;
}
$throttle->recordFailure('ben@example.com', 400);
$throttle->reset('ben@example.com');
echo 'ben after reset blocked: ' . var_export($throttle->isBlocked('ben@example.com', 401), true) . PHP_EOL;
```

Expected output:

```text
t=25 blocked: true
t=299 blocked: true
t=310 blocked: false
t=330 blocked: false
ben after reset blocked: false
```

- Failures are stored as timestamps per lower-cased email. `recent()` drops timestamps that are not newer than
  `now - 300`, so old failures stop counting automatically.
- At t=299 all three failures (0, 10, 20) are still inside the window. At t=310 the failure at t=0 and at t=10
  have expired (310 - 300 = 10, and only values greater than 10 count), leaving one.
- Passing `$now` in instead of calling `time()` makes the class deterministic and testable; production code
  passes `time()`.
- A production version stores the counters in a database or Redis and also counts per IP address, so an attacker
  cannot try one password against thousands of accounts.

#### Example: Solution 4: the login script, fixed

```php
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
```

Expected output:

```text
Welcome back, Kim &lt;Admin&gt;
Session now: {"user_id":1}
Invalid email or password.
Invalid email or password.
```

- The query uses a named placeholder; the injection attempt is just an unknown email.
- `password_verify()` replaces the MD5 comparison, and both failure cases give the same message.
- After a successful login the session is replaced with a fresh one containing only the user id: the
  attacker's planted data is gone. In a real request this is `session_regenerate_id(true)` followed by
  `$_SESSION['user_id'] = ...`.
- The name is escaped on output (`Kim &lt;Admin&gt;`), and the posted email is never echoed back.
- Database credentials no longer appear in this logic; in production they come from the environment.

#### Example: Solution 5: one-time password reset tokens

```php
<?php
declare(strict_types=1);

final class PasswordResets
{
    private const LIFETIME = 1800;

    /** @var array<string, array{user_id: int, expires: int}> keyed by sha256(token) */
    private array $rows = [];

    public function create(int $userId, int $now): string
    {
        $token = bin2hex(random_bytes(32));
        $this->rows[hash('sha256', $token)] = ['user_id' => $userId, 'expires' => $now + self::LIFETIME];
        return $token;
    }

    public function redeem(string $token, int $now): ?int
    {
        $key = hash('sha256', $token);
        $row = $this->rows[$key] ?? null;
        if ($row === null) {
            return null;
        }
        unset($this->rows[$key]);
        return $now <= $row['expires'] ? $row['user_id'] : null;
    }
}

$resets = new PasswordResets();
$token = $resets->create(7, 1000);
echo 'Token length: ' . strlen($token) . PHP_EOL;
echo 'Redeem at t=1500: ' . var_export($resets->redeem($token, 1500), true) . PHP_EOL;
echo 'Redeem again: ' . var_export($resets->redeem($token, 1501), true) . PHP_EOL;

$late = $resets->create(8, 1000);
echo 'Redeem after expiry: ' . var_export($resets->redeem($late, 2801), true) . PHP_EOL;
echo 'Unknown token: ' . var_export($resets->redeem(str_repeat('f', 64), 1000), true) . PHP_EOL;
```

Expected output:

```text
Token length: 64
Redeem at t=1500: 7
Redeem again: NULL
Redeem after expiry: NULL
Unknown token: NULL
```

- The token is 32 random bytes (64 hex characters). Only its SHA-256 is stored, so a leaked table contains no
  usable reset links. A fast hash is fine here because the token is long and random, unlike a password.
- Looking the row up by the hash is safe: the attacker would need the token to compute it.
- `redeem()` deletes the row before checking the expiry, so a token works at most once.
- The token created at t=1000 expires at t=2800, so t=2801 is too late.
- After a successful reset, a real application also ends the user's other sessions and remember-me tokens.
