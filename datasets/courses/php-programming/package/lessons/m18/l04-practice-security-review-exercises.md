## Learning objectives

- Find and fix vulnerabilities in short realistic code samples.
- Explain each finding with its cause, impact and fix.

## Beginner

**B1.** Name the vulnerability in `echo "<p>Hello " . $_GET['name'] . "</p>";` and write the fix.

**B2.** List five things that must never be logged.

## Intermediate

**I1.** A password reset link contains `?user=42&token=abc` where the token is `md5((string) $userId)`. Explain why this is insecure and design a better token (random, hashed in the database, expiring, single use).

**I2.** Write a function `safe_redirect(string $target, array $allowedHosts): string` that prevents open redirects.

## Advanced

**A1.** Write a login throttle that locks an account for 15 minutes after five failures in ten minutes, without revealing whether the account exists.

## Debugging exercise

```php
$file = $_GET['page'] . '.php';
include $file;
```

**What is wrong?** This is a local (and, with `allow_url_include`, remote) file inclusion: the user chooses which file PHP executes, for example `../../config/secrets` or a path to an uploaded file. Fix: map allowed page keys to files with an allow list (`['home' => 'home.php', 'about' => 'about.php']`) and never build an include path from input.

## Real-world scenario

Your school portal has an endpoint `/reports/download?file=marks_2025.pdf`. Describe at least four checks that make it safe (authentication, authorisation for that file, path traversal protection, content type and download headers).

#### Example: B1 and I2 solution

```php
<?php
declare(strict_types=1);

function greeting(string $name): string
{
    return '<p>Hello ' . htmlspecialchars($name, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') . '</p>';
}

function safe_redirect(string $target, array $allowedHosts, string $fallback = '/'): string
{
    if ($target === '' || str_contains($target, '\\') || preg_match('/[\x00-\x1F]/', $target) === 1) {
        return $fallback;
    }
    if (str_starts_with($target, '/') && !str_starts_with($target, '//')) {
        return $target;                                      // local path
    }
    $host = parse_url($target, PHP_URL_HOST);
    $scheme = parse_url($target, PHP_URL_SCHEME);
    if ($scheme === 'https' && is_string($host) && in_array(strtolower($host), $allowedHosts, true)) {
        return $target;
    }
    return $fallback;
}

echo greeting('<script>alert(1)</script>'), "\n";
$hosts = ['school.example'];
foreach (['/dashboard', '//evil.example/x', 'https://school.example/a', 'https://evil.example/', 'javascript:alert(1)', "/ok\r\nSet-Cookie: x=1", '/\\evil.example'] as $t) {
    echo str_pad(json_encode($t), 40), safe_redirect($t, $hosts), "\n";
}
```

Expected output:

```text
<p>Hello &lt;script&gt;alert(1)&lt;/script&gt;</p>
"\/dashboard"                           /dashboard
"\/\/evil.example\/x"                   /
"https:\/\/school.example\/a"           https://school.example/a
"https:\/\/evil.example\/"              /
"javascript:alert(1)"                   /
"\/ok\r\nSet-Cookie: x=1"               /
"\/\\evil.example"                      /
```

Output encoding turns the script tag into harmless text. Only local paths and https URLs on an allow-listed host are accepted for redirects; protocol-relative URLs, other schemes, control characters and backslashes fall back to `/`.

#### Example: I1 solution: password reset tokens

```php
<?php
declare(strict_types=1);

final class ResetTokens
{
    /** @var array<string, array{user:int, expires:int, used:bool}> hash => record */
    private array $store = [];

    public function issue(int $userId, int $now, int $ttl = 3600): string
    {
        $token = bin2hex(random_bytes(32));
        $this->store[hash('sha256', $token)] = ['user' => $userId, 'expires' => $now + $ttl, 'used' => false];
        return $token;
    }

    public function consume(string $token, int $now): ?int
    {
        $key = hash('sha256', $token);
        $rec = $this->store[$key] ?? null;
        if ($rec === null || $rec['used'] || $rec['expires'] < $now) {
            return null;
        }
        $this->store[$key]['used'] = true;
        return $rec['user'];
    }
}

$tokens = new ResetTokens();
$t = $tokens->issue(42, 1000);
echo 'token length: ', strlen($t), "\n";
var_dump($tokens->consume($t, 1500));
var_dump($tokens->consume($t, 1501));
$t2 = $tokens->issue(42, 2000);
var_dump($tokens->consume($t2, 2000 + 3601));
var_dump($tokens->consume(md5('42'), 2000));
```

Expected output:

```text
token length: 64
int(42)
NULL
NULL
NULL
```

Tokens are random (not derived from the user id), stored only as a hash, expire after an hour and work once. A guessable `md5` of the id is rejected because it was never issued.

#### Example: A1 solution: login throttling without revealing accounts

```php
<?php
declare(strict_types=1);

final class LoginThrottle
{
    /** @var array<string, list<int>> */
    private array $failures = [];

    public function __construct(private int $max = 5, private int $window = 600, private int $lock = 900) {}

    public function isLocked(string $key, int $now): bool
    {
        $recent = array_filter($this->failures[$key] ?? [], fn (int $t) => $t > $now - $this->window);
        if (count($recent) < $this->max) {
            return false;
        }
        return max($recent) + $this->lock > $now;
    }

    public function fail(string $key, int $now): void
    {
        $this->failures[$key][] = $now;
    }
}

function attempt(LoginThrottle $t, string $email, string $password, int $now, array $users): string
{
    $key = strtolower($email);                              // tracked for unknown emails too
    if ($t->isLocked($key, $now)) {
        return 'Too many attempts, try again later';
    }
    $hash = $users[$key] ?? password_hash('dummy', PASSWORD_DEFAULT);
    if (password_verify($password, $hash) && isset($users[$key])) {
        return 'Welcome';
    }
    $t->fail($key, $now);
    return 'Invalid email or password';
}

$users = ['asha@school.test' => password_hash('correct-password', PASSWORD_DEFAULT)];
$t = new LoginThrottle();
foreach ([0, 10, 20, 30, 40] as $time) {
    echo attempt($t, 'asha@school.test', 'guess', $time, $users), "\n";
}
echo attempt($t, 'asha@school.test', 'correct-password', 50, $users), "\n";
echo attempt($t, 'asha@school.test', 'correct-password', 1000, $users), "\n";
echo attempt($t, 'ghost@school.test', 'x', 1001, $users), "\n";
```

Expected output:

```text
Invalid email or password
Invalid email or password
Invalid email or password
Invalid email or password
Invalid email or password
Too many attempts, try again later
Welcome
Invalid email or password
```

After five failures the account is locked even for the correct password, and unknown emails are tracked and answered with the same messages as real accounts, so the throttle does not reveal which accounts exist. Once 900 seconds have passed the lock ends.
