"""PHP-101 Module 18: Security review and final assessment."""

from h import A, C, L, MOD, Q, links

L1 = L("Security Review: Finding and Fixing Common Vulnerabilities", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- review PHP code systematically for injection, cross-site scripting, broken authentication and access control problems,
- recognise insecure patterns for file uploads, includes and deserialisation,
- replace each vulnerable pattern with a safe one,
- explain the principle behind each fix, not just the code,
- use a written checklist for a code review.

## How to review code for security

A security review asks one question of every place where data crosses a boundary: **where does this value come from, where does it go, and what can an attacker do with it?** Inputs are everything a user or another system controls: `$_GET`, `$_POST`, `$_COOKIE`, `$_FILES`, request headers, the request body, URLs, file names, and also data from the database that was stored earlier. Sinks are the dangerous places where data is used: SQL queries, HTML output, shell commands, file paths, `include` statements, redirects, `unserialize` and `eval`. A vulnerability exists when untrusted input reaches a sink without validation or encoding suited to that sink.

## The main categories

**Injection.** When input is concatenated into an SQL query, the attacker changes the structure of the query. The fix is always the same: prepared statements with bound parameters. The same idea applies to shell commands (avoid them; if unavoidable use `escapeshellarg` and fixed command names) and to LDAP and other query languages.

**Cross-site scripting (XSS).** When input is printed into HTML without encoding, an attacker's JavaScript runs in other users' browsers and can steal sessions or act as the user. The fix is context-aware output encoding: `htmlspecialchars($v, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8')` for HTML text and attributes, `json_encode` for data in scripts, and URL encoding for URLs. A Content-Security-Policy header adds a second layer.

**Broken authentication and session handling.** Store passwords with `password_hash`, regenerate the session id after login, set cookie flags (`HttpOnly`, `Secure`, `SameSite`), limit login attempts, and give a generic message for failed logins.

**Broken access control.** The most common serious problem: a user changes `?id=5` to `?id=6` and sees someone else's data. Every request that reads or changes a record must check that the current user is allowed to do so. Authentication is not authorisation.

**CSRF.** A malicious page makes the victim's browser send a state-changing request with the victim's cookies. Defend with a per-session token compared with `hash_equals`, and `SameSite` cookies.

**File uploads and includes.** Never trust the file name or the `Content-Type` sent by the client. Check size, detect the type from the content (`finfo`), generate your own file name, store uploads outside the web root or in a location where PHP execution is disabled. Never build an `include` path from user input (local and remote file inclusion).

**Deserialisation.** `unserialize()` on untrusted data can instantiate arbitrary objects and trigger code. Use `json_decode` for data from outside, or pass `['allowed_classes' => false]`.

**Information disclosure.** Stack traces, SQL errors and file paths help attackers. Show generic errors to users and log the details.

## A systematic method

Read the code once to find every input and every sink, then trace each input to its sinks. Mark each place with the control that protects it (binding, encoding, authorisation check, token). Anything without a control is a finding. Rate findings by impact and likelihood, fix the serious ones first, and write a test that fails before the fix and passes after it.
""", code=[
    C("SQL injection: vulnerable vs fixed", r"""
<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, role TEXT);
    INSERT INTO users (email, role) VALUES ('asha@school.test', 'requester'), ('root@school.test', 'admin');");

function find_vulnerable(PDO $pdo, string $email): array
{
    return $pdo->query("SELECT email, role FROM users WHERE email = '$email'")->fetchAll(PDO::FETCH_ASSOC);
}

function find_safe(PDO $pdo, string $email): array
{
    $stmt = $pdo->prepare('SELECT email, role FROM users WHERE email = :email');
    $stmt->execute([':email' => $email]);
    return $stmt->fetchAll(PDO::FETCH_ASSOC);
}

$attack = "x' OR '1'='1";
echo 'normal, vulnerable: ', json_encode(find_vulnerable($pdo, 'asha@school.test')), "\n";
echo 'attack, vulnerable: ', count(find_vulnerable($pdo, $attack)), " rows leaked\n";
echo 'attack, safe: ', count(find_safe($pdo, $attack)), " rows\n";
echo 'normal, safe: ', json_encode(find_safe($pdo, 'asha@school.test')), "\n";
""", r"""
normal, vulnerable: [{"email":"asha@school.test","role":"requester"}]
attack, vulnerable: 2 rows leaked
attack, safe: 0 rows
normal, safe: [{"email":"asha@school.test","role":"requester"}]
""", "The attack changes the meaning of the concatenated query so that the condition is always true and every user is returned. With a bound parameter the same text is just a value that matches no email."),
    C("Broken access control: the IDOR fix", r"""
<?php
declare(strict_types=1);

$invoices = [
    1 => ['id' => 1, 'owner' => 10, 'total' => 120],
    2 => ['id' => 2, 'owner' => 11, 'total' => 999],
];

function show_vulnerable(array $invoices, array $user, int $id): ?array
{
    return $invoices[$id] ?? null;                     // any logged-in user can read any id
}

function show_safe(array $invoices, array $user, int $id): ?array
{
    $inv = $invoices[$id] ?? null;
    if ($inv === null || ($inv['owner'] !== $user['id'] && $user['role'] !== 'admin')) {
        return null;                                    // same answer for "missing" and "not yours"
    }
    return $inv;
}

$user = ['id' => 10, 'role' => 'customer'];
echo 'vulnerable, own invoice: ', json_encode(show_vulnerable($invoices, $user, 1)), "\n";
echo 'vulnerable, invoice 2: ', json_encode(show_vulnerable($invoices, $user, 2)), "\n";
echo 'safe, invoice 2: ', json_encode(show_safe($invoices, $user, 2)), "\n";
echo 'safe, missing invoice: ', json_encode(show_safe($invoices, $user, 77)), "\n";
echo 'safe, admin reads 2: ', json_encode(show_safe($invoices, ['id' => 1, 'role' => 'admin'], 2)), "\n";
""", r"""
vulnerable, own invoice: {"id":1,"owner":10,"total":120}
vulnerable, invoice 2: {"id":2,"owner":11,"total":999}
safe, invoice 2: null
safe, missing invoice: null
safe, admin reads 2: {"id":2,"owner":11,"total":999}
""", "Changing the id in the URL is enough to read somebody else's invoice in the vulnerable version. The safe version checks ownership on every read and gives the same answer for missing and foreign records."),
    C("Safe file upload checks", r"""
<?php
declare(strict_types=1);

function check_upload(string $originalName, string $content, int $maxBytes = 1_000_000): array
{
    $problems = [];
    if (strlen($content) === 0 || strlen($content) > $maxBytes) {
        $problems[] = 'size out of range';
    }
    $finfo = new finfo(FILEINFO_MIME_TYPE);
    $mime = $finfo->buffer($content);
    $allowed = ['image/png' => 'png', 'image/jpeg' => 'jpg', 'text/plain' => 'txt'];
    if (!isset($allowed[$mime])) {
        $problems[] = "type $mime not allowed";
    }
    $ext = strtolower(pathinfo($originalName, PATHINFO_EXTENSION));
    if (isset($allowed[$mime]) && $ext !== $allowed[$mime] && !($mime === 'image/jpeg' && $ext === 'jpeg')) {
        $problems[] = "extension .$ext does not match content";
    }
    $stored = $problems === [] ? bin2hex(random_bytes(8)) . '.' . $allowed[$mime] : null;   // our own name, never the client's
    return ['ok' => $problems === [], 'problems' => $problems, 'stored_as_ext' => $stored === null ? null : pathinfo($stored, PATHINFO_EXTENSION)];
}

$png = base64_decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==');
echo json_encode(check_upload('photo.png', $png)), "\n";
echo json_encode(check_upload('shell.php', "<?php system(\$_GET['c']);")), "\n";
echo json_encode(check_upload('evil.png', "<?php echo 'hi';")), "\n";
echo json_encode(check_upload('notes.txt', 'plain notes')), "\n";
echo json_encode(check_upload('empty.txt', '')), "\n";
""", r"""
{"ok":true,"problems":[],"stored_as_ext":"png"}
{"ok":false,"problems":["type text\/x-php not allowed"],"stored_as_ext":null}
{"ok":false,"problems":["type text\/x-php not allowed"],"stored_as_ext":null}
{"ok":true,"problems":[],"stored_as_ext":"txt"}
{"ok":false,"problems":["size out of range","type application\/x-empty not allowed"],"stored_as_ext":null}
""", "The content, not the file name or the client's declared type, decides. A PHP script renamed to `.png` is rejected because its content is not an image, and accepted files are stored under a random name with a known extension."),
], after=r"""
## Common mistakes

- Treating data from the database as safe for HTML output.
- Validating only in JavaScript.
- Checking authentication but not ownership of the record.
- Trusting `$_FILES['f']['type']` or the original file name.
- Using `unserialize` on cookies or request data.
- Printing exception messages to the user.
""", links=links("security", "owasp_sqli", "owasp_xss", "owasp_csrf", "owasp_passwords"))

L2 = L("Hardening and Deployment: Configuration, Headers, Secrets and Logging", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- configure PHP safely for production (error display, logging, session settings),
- send security headers and explain what each one does,
- keep secrets out of source code using environment variables,
- design logging that helps investigations without leaking personal data,
- prepare a deployment checklist including dependency audits.

## Configuration

Many security problems come from configuration, not code. For a production server set `display_errors = Off` and `log_errors = On` so errors go to a log file and not to the browser, `expose_php = Off` to avoid advertising the PHP version, and `session.use_strict_mode = 1`, `session.cookie_httponly = 1`, `session.cookie_secure = 1` and `session.cookie_samesite = Lax`. Keep `allow_url_include` disabled (it is by default), and use `open_basedir` where practical. Use the production `php.ini` template that ships with PHP as a starting point and keep it in version control. Development and production must have different settings: verbose errors are useful on your laptop and dangerous on a public server.

## Document root and files

Only the `public` directory is reachable from the web. Configuration files, `.env`, source code, `vendor/`, database files and logs live outside it. Block access to hidden files (`.git`, `.env`) in the web server configuration. Uploaded files go to a directory where PHP is not executed, or outside the web root and are served through a script that checks permissions.

## Secrets

Database passwords, API keys and signing keys do not belong in source code or in version control. Provide them through **environment variables** or a secrets manager, read them once at start-up and fail fast with a clear message if one is missing. Rotate a secret immediately if it was ever committed, because removing it from the latest commit does not remove it from history.

## Security headers

| Header | Purpose |
|---|---|
| `Content-Security-Policy` | limits where scripts, styles and frames may load from; a strong defence against XSS |
| `X-Content-Type-Options: nosniff` | stops browsers guessing a different content type |
| `X-Frame-Options: DENY` or CSP `frame-ancestors` | prevents clickjacking |
| `Referrer-Policy: strict-origin-when-cross-origin` | limits information sent in the `Referer` header |
| `Strict-Transport-Security` | tells browsers to use HTTPS only (send over HTTPS) |
| `Permissions-Policy` | disables browser features you do not use |

## HTTPS

Every login page, API and session cookie must be served over HTTPS. Redirect HTTP to HTTPS and use the `Secure` cookie flag.

## Logging and monitoring

Log security-relevant events: failed and successful logins, permission denials, password changes, validation failures at boundaries and unexpected exceptions, each with a timestamp, a request id and the user id. Never log passwords, tokens, full card numbers or session ids, and be careful with personal data. Control characters in logged values must be removed or escaped so an attacker cannot forge log lines. Logs are only useful if someone reads alerts: set up monitoring for sudden spikes in failures.

## Dependencies and updates

Run `composer audit` regularly, update packages and PHP itself to supported versions, and remove packages you do not use. Pin versions with `composer.lock` and review changes when you update.

## Deployment checklist

Production `php.ini` applied; errors off in the browser and on in the log; HTTPS enforced; only `public/` exposed; secrets from the environment; database user with least privilege; backups tested; `composer install --no-dev --optimize-autoloader`; migrations run; headers set; log rotation configured.
""", code=[
    C("Security headers and an environment-based config", r"""
<?php
declare(strict_types=1);

function security_headers(bool $https): array
{
    $h = [
        'Content-Security-Policy' => "default-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'",
        'X-Content-Type-Options' => 'nosniff',
        'Referrer-Policy' => 'strict-origin-when-cross-origin',
        'Permissions-Policy' => 'camera=(), microphone=(), geolocation=()',
    ];
    if ($https) {
        $h['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains';
    }
    return $h;
}

final class Config
{
    public function __construct(private array $env) {}

    public function required(string $key): string
    {
        $value = $this->env[$key] ?? '';
        if ($value === '') {
            throw new RuntimeException("Missing required setting $key");
        }
        return $value;
    }

    public function get(string $key, string $default): string
    {
        return ($this->env[$key] ?? '') !== '' ? $this->env[$key] : $default;
    }
}

foreach (security_headers(true) as $name => $value) {
    echo "$name: $value\n";
}
echo count(security_headers(false)), " headers without HTTPS\n";

$config = new Config(['DB_DSN' => 'sqlite:/var/app/app.db', 'APP_ENV' => 'production']);
echo $config->required('DB_DSN'), ' ', $config->get('LOG_LEVEL', 'warning'), "\n";
try {
    $config->required('JWT_SECRET');
} catch (RuntimeException $e) {
    echo $e->getMessage(), "\n";
}
""", r"""
Content-Security-Policy: default-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
Strict-Transport-Security: max-age=31536000; includeSubDomains
4 headers without HTTPS
sqlite:/var/app/app.db warning
Missing required setting JWT_SECRET
""", "Required secrets are read from the environment and the application stops with a clear message when one is missing, instead of running with an insecure default. HSTS is only added when the request is served over HTTPS."),
    C("Safe logging: redaction and log-forging protection", r"""
<?php
declare(strict_types=1);

final class SecurityLog
{
    private const SENSITIVE = ['password', 'token', 'authorization', 'session_id', 'card'];

    /** @var list<string> */
    public array $lines = [];

    public function event(string $event, array $context = []): void
    {
        foreach ($context as $k => $v) {
            $context[$k] = in_array(strtolower((string) $k), self::SENSITIVE, true) ? '[redacted]' : $this->clean((string) $v);
        }
        ksort($context);
        $pairs = array_map(fn ($k, $v) => "$k=\"$v\"", array_keys($context), $context);
        $this->lines[] = "event=$event " . implode(' ', $pairs);
    }

    private function clean(string $value): string
    {
        return mb_substr(preg_replace('/[\x00-\x1F\x7F]+/u', ' ', $value) ?? '', 0, 100);   // no line breaks, bounded length
    }
}

$log = new SecurityLog();
$log->event('login_failed', ['email' => "asha@school.test\nevent=login_ok user=admin", 'password' => 'hunter2', 'ip' => '203.0.113.9']);
$log->event('login_ok', ['user' => '7', 'token' => 'abc123']);
$log->event('note', ['text' => str_repeat('x', 300)]);
foreach ($log->lines as $line) {
    echo strlen($line) > 120 ? substr($line, 0, 117) . '...' : $line, "\n";
}
echo count($log->lines), " log lines (one per event)\n";
""", r"""
event=login_failed email="asha@school.test event=login_ok user=admin" ip="203.0.113.9" password="[redacted]"
event=login_ok token="[redacted]" user="7"
event=note text="xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
3 log lines (one per event)
""", "The forged line break in the email is replaced by a space, so the attacker cannot fake an `event=login_ok` entry. Secrets are redacted by key name and long values are cut."),
], after=r"""
## Common mistakes

- Leaving `display_errors` on in production.
- Committing `.env` files or API keys.
- Setting a CSP that allows `unsafe-inline` for scripts and then relying on it.
- Logging passwords or session tokens, or logging nothing at all.
- Running the database as an all-powerful user.
- Never updating PHP or dependencies.
""", links=links("security", "session_security", "owasp_session", "composer_basic"))

L3 = L("Testing, Code Quality and Your Next Steps", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain the purpose of automated tests and write them with PHPUnit conventions,
- use static analysis and coding standards to find problems early,
- prepare for the final assessment with a plan covering the course topics,
- choose next steps in the PHP ecosystem.

## Why test

Tests are executable specifications. They tell you whether a change broke something within seconds, they document the intended behaviour, and they make refactoring safe. For the security topics of this module they are especially valuable: a test that tries an injection string, a foreign record id or a request without a CSRF token proves the control still works after the next change. In the capstone you wrote a tiny test harness; real projects use **PHPUnit**, which provides test classes, assertions, data providers, mocks and reports.

## PHPUnit in brief

A test is a class in the `Tests` namespace extending `PHPUnit\Framework\TestCase`; each public method whose name starts with `test` (or that carries the `#[Test]` attribute) is a test. Inside it you arrange the objects, act on them and call assertions such as `assertSame`, `assertTrue`, `assertCount` and `expectException`. A **data provider** supplies several input and expected-output pairs to one test method. Install PHPUnit as a dev dependency (`composer require --dev phpunit/phpunit`) and run it with `vendor/bin/phpunit`. Because PHPUnit needs Composer packages that are not part of this course environment, the examples in this course use a minimal harness with the same arrange-act-assert structure; the move to PHPUnit is mostly a change of syntax.

## What to test

Test behaviour at the boundaries of your rules: valid and invalid input, the smallest and largest allowed values, forbidden actions, error paths and security cases. Do not test PHP itself or private details. Keep tests independent (each builds its own data, for example an in-memory SQLite database), fast and deterministic: no real clock, network or random values unless you control them.

## Static analysis and coding standards

**PHPStan** and **Psalm** analyse your code without running it and report type errors, undefined methods and impossible conditions. A higher level means stricter checks; start low and raise it. **PHP-CS-Fixer** or **PHP_CodeSniffer** enforce a coding standard such as PSR-12 automatically so that reviews can focus on design. Running tests, static analysis and the style check in a **continuous integration** pipeline on every push keeps the main branch healthy.

## Performance and maintainability

Measure before optimising. The usual wins are database indexes and avoiding queries inside loops, caching expensive results, enabling OPcache in production and generating an optimised Composer autoloader. For maintainability keep functions short, name things clearly, prefer small classes with one responsibility and handle errors with exceptions.

## Preparing for the final assessment

Review the topics in this order: syntax, types and control flow; functions and arrays; strings and regular expressions; forms and validation; sessions and CSRF; files and JSON; OOP; exceptions; PDO and transactions; authentication and security; REST APIs; Composer, namespaces and MVC; and the security review. For each topic, rewrite one example from memory and explain every line. The final assessment is closed-book in spirit: first answer without looking, then check against the answer key.

## Where to go next

Learn a framework (Laravel or Symfony), read the PHP manual's language reference, practise with small projects, contribute to an open-source package, and follow the security advisories for the tools you use. The habits from this course (validate input, encode output, prepared statements, least privilege, tests) apply in every framework.
""", code=[
    C("A data-provider style test of a validator", r"""
<?php
declare(strict_types=1);

function is_valid_username(string $name): bool
{
    return preg_match('/^[a-z][a-z0-9_]{2,19}$/D', $name) === 1;
}

/** @return list<array{string, bool}> */
function username_cases(): array
{
    return [
        ['asha', true],
        ['a1_', true],
        ['ab', false],
        ['1abc', false],
        ['Asha', false],
        [str_repeat('a', 20), true],
        [str_repeat('a', 21), false],
        ["asha\n", false],
        ['', false],
        ['rm -rf', false],
    ];
}

$failures = 0;
foreach (username_cases() as $i => [$input, $expected]) {
    $actual = is_valid_username($input);
    $ok = $actual === $expected;
    $failures += $ok ? 0 : 1;
    printf("%2d %-6s %s\n", $i + 1, $ok ? 'PASS' : 'FAIL', json_encode($input));
}
echo $failures === 0 ? "all cases passed\n" : "$failures failed\n";
""", r"""
 1 PASS   "asha"
 2 PASS   "a1_"
 3 PASS   "ab"
 4 PASS   "1abc"
 5 PASS   "Asha"
 6 PASS   "aaaaaaaaaaaaaaaaaaaa"
 7 PASS   "aaaaaaaaaaaaaaaaaaaaa"
 8 PASS   "asha\n"
 9 PASS   ""
10 PASS   "rm -rf"
all cases passed
""", "The same test logic runs against many inputs, as a PHPUnit data provider would. Case 8 (a trailing newline) is the interesting one: without the `D` modifier PHP's `$` also matches just before a final newline, so `\"asha\\n\"` would be accepted. Writing the test case is how you find this kind of bug; the `D` modifier fixes it."),
], after=r"""
## Common mistakes

- Writing tests that depend on each other or on the current time.
- Testing only the happy path.
- Ignoring static analysis warnings instead of fixing or documenting them.
- Optimising without measuring.
- Starting the final assessment without reviewing the topics.
""", links=links("phpunit", "psr12", "composer_intro", "traversy_beginners"))

practice = L("Practice: Security Review Exercises", 60, r"""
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
""", code=[
    C("B1 and I2 solution", r"""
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
""", r"""
<p>Hello &lt;script&gt;alert(1)&lt;/script&gt;</p>
"\/dashboard"                           /dashboard
"\/\/evil.example\/x"                   /
"https:\/\/school.example\/a"           https://school.example/a
"https:\/\/evil.example\/"              /
"javascript:alert(1)"                   /
"\/ok\r\nSet-Cookie: x=1"               /
"\/\\evil.example"                      /
""", "Output encoding turns the script tag into harmless text. Only local paths and https URLs on an allow-listed host are accepted for redirects; protocol-relative URLs, other schemes, control characters and backslashes fall back to `/`."),
    C("I1 solution: password reset tokens", r"""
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
""", r"""
token length: 64
int(42)
NULL
NULL
NULL
""", "Tokens are random (not derived from the user id), stored only as a hash, expire after an hour and work once. A guessable `md5` of the id is rejected because it was never issued."),
    C("A1 solution: login throttling without revealing accounts", r"""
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
""", r"""
Invalid email or password
Invalid email or password
Invalid email or password
Invalid email or password
Invalid email or password
Too many attempts, try again later
Welcome
Invalid email or password
""", "After five failures the account is locked even for the correct password, and unknown emails are tracked and answered with the same messages as real accounts, so the throttle does not reveal which accounts exist. Once 900 seconds have passed the lock ends."),
])

quiz = L("Final Assessment: PHP Programming", 60, r"""
## Learning objectives

- Demonstrate understanding of the whole course: language fundamentals, functions and data structures, forms and sessions, files and JSON, object-oriented programming, exceptions, databases, security, REST APIs, Composer and MVC.
- Use the answer key and explanations to identify the topics you should review again.

## Instructions

This **final assessment** has twenty questions. Work through it without looking at the lessons first, then compare your answers with the answer key and read every explanation, including those of the questions you answered correctly. A score of 80 percent or more shows that you are ready for professional PHP work with the topics covered in this course.
""", quiz=[
    Q("mcq", "What does `declare(strict_types=1);` change?", 1,
      "Scalar type declarations are enforced for calls made from that file; `'5'` is not silently converted to the integer `5`.",
      options=["It enables strict error reporting", "Scalar type declarations are enforced without coercion", "It disables type juggling for all files", "It makes variables immutable"]),
    Q("output", "What does this print?", "3",
      "`count()` returns the number of elements; the duplicate key `1` overwrote the earlier value.",
      code="<?php\n$a = [1 => 'a', 2 => 'b', 1 => 'c', 'x' => 'd'];\necho count($a);"),
    Q("mcq", "Which function should be used to output untrusted text inside an HTML element?", 2,
      "`htmlspecialchars` with `ENT_QUOTES` and UTF-8 encodes characters that have meaning in HTML.",
      options=["strip_tags", "addslashes", "htmlspecialchars", "urlencode"]),
    Q("truefalse", "`==` and `===` always give the same result for values of the same type.", False,
      "They differ for numeric strings, for example `'1e3' == '1000'` is true but `'1e3' === '1000'` is false."),
    Q("mcq", "What is the correct way to store a user password?", 3,
      "Use `password_hash()` and verify with `password_verify()`; never store reversible or fast hashes.",
      options=["md5($password)", "sha1($password . $salt)", "base64_encode($password)", "password_hash($password, PASSWORD_DEFAULT)"]),
    Q("fill", "To prevent session fixation, call ___(true) right after a successful login.", "session_regenerate_id",
      "A new session id is issued and the old one is deleted."),
    Q("mcq", "A PDO query uses `WHERE email = :email` with `execute([':email' => $input])`. What does this prevent?", 0,
      "The value is sent separately from the SQL text, so it can never change the query structure (SQL injection).",
      options=["SQL injection through that value", "Cross-site scripting", "CSRF", "Brute-force logins"]),
    Q("short", "Why are the update of a ticket and its history row written in one transaction?", "So both succeed or both fail and the audit trail never disagrees with the data.",
      "Use `beginTransaction`, `commit` and `rollBack` in a `catch`."),
    Q("mcq", "Which HTTP status is best for a request with valid JSON that fails validation rules?", 2,
      "422 signals a well-formed request whose content is not acceptable; 400 is for malformed requests.",
      options=["200", "401", "422", "500"]),
    Q("truefalse", "A request for a record that belongs to another user should return 403 so the user knows it exists.", False,
      "Return 404: it avoids revealing that the record exists."),
    Q("multi", "Which of these are idempotent HTTP methods?", [0, 1, 2],
      "GET, PUT and DELETE can be repeated with the same final state; POST normally creates a new resource each time.",
      options=["GET", "PUT", "DELETE", "POST"]),
    Q("output", "What does this print?", "Hi A.",
      "The child class overrides the parent's method and does not call `parent::hi()`, so only the child's text is printed.",
      code="<?php\nclass P { function hi(): string { return 'Hi P.'; } }\nclass C extends P { function hi(): string { return 'Hi A.'; } }\necho (new C)->hi();"),
    Q("mcq", "Which feature lets two unrelated classes share a method implementation without inheritance?", 1,
      "A trait provides reusable methods that a class includes with `use`.",
      options=["An interface", "A trait", "An abstract class", "A closure"]),
    Q("short", "What is the difference between `catch (Exception $e)` and `catch (Throwable $e)`?", "`Throwable` also catches `Error` types (such as `TypeError`); `Exception` does not.",
      "Both `Exception` and `Error` implement `Throwable`."),
    Q("mcq", "With PSR-4 and the mapping `\"App\\\\\": \"src/\"`, where is the class `App\\Http\\Router`?", 2,
      "Remove the prefix, convert backslashes to slashes and add `.php`: `src/Http/Router.php`.",
      options=["App/Http/Router.php", "src/App/Http/Router.php", "src/Http/Router.php", "vendor/App/Router.php"]),
    Q("truefalse", "`composer.lock` should be committed for an application.", True,
      "It records the exact versions so that every environment installs the same code."),
    Q("debug", "This code reads JSON from a request: `$data = $_POST['title'];` and the client sends `application/json`. What is wrong?", "`$_POST` is only filled for form-encoded bodies; read `php://input` and use `json_decode`.",
      "`json_decode(file_get_contents('php://input'), true, 512, JSON_THROW_ON_ERROR)`."),
    Q("mcq", "Which header makes the browser refuse to guess a different MIME type than the declared one?", 0,
      "`X-Content-Type-Options: nosniff`.",
      options=["X-Content-Type-Options: nosniff", "X-Powered-By", "Server", "Accept-Ranges"]),
    Q("multi", "Which controls protect against CSRF?", [0, 2],
      "A per-session token checked with `hash_equals` and `SameSite` cookies. `htmlspecialchars` protects against XSS and prepared statements against SQL injection.",
      options=["Anti-CSRF token", "htmlspecialchars", "SameSite cookie attribute", "Prepared statements"]),
    Q("short", "Name two things that must be different between a development and a production php.ini.", "Errors are displayed in development (`display_errors=On`) but only logged in production; secure session cookie flags are enabled in production.",
      "Also `expose_php=Off` and HTTPS-only cookies in production."),
])

assignment = L("Assignment: Security Audit and Remediation", 90, r"""
## Learning objectives

- Audit a vulnerable code sample, classify each finding and implement a fix with a test.
- Write the audit findings in a way a project owner can act on.

## Context

You have been asked to review a small notes application before it goes live. The vulnerable version below mixes several problems that you have learned to recognise. Your deliverable has two parts: a findings table (location, category, impact, fix) and a corrected implementation with tests that prove each fix. The reference solution shows the corrected code and the checks.
""", assignment=A(
    "Audit and fix a notes application",
    r"""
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
""",
    [
        "A findings table with at least eight findings (SQL injection x2, XSS, missing CSRF on a state-changing GET, missing authorisation on delete, weak password storage, file inclusion, missing validation), each with category, impact and fix.",
        "A corrected search using a prepared statement and escaped LIKE wildcards.",
        "Escaped output for titles and bodies.",
        "A delete that uses POST, requires a CSRF token and checks that the note belongs to the user (or the user is an admin).",
        "Registration that validates the email, requires a password of at least 10 characters and stores `password_hash`.",
        "A page loader based on an allow list.",
        "Automated checks (at least six) that prove the fixes, including an injection string, a foreign note id and a missing CSRF token.",
    ],
    [("Completeness and accuracy of the findings", 25), ("Correct fixes for injection and XSS", 20), ("Authorisation, CSRF and request method", 20), ("Password storage and validation", 10), ("File inclusion and allow lists", 10), ("Tests and evidence", 15)],
    ["Start with a table of inputs and sinks, then mark each unprotected path.", "Write each test first so it fails on the vulnerable code."],
    C("Audit and remediation reference solution", r"""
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
""", r"""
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
""", "Every finding from the table has a check: the injection string and the literal percent sign test the search, the encoded markup tests the output, the three delete checks cover method, CSRF and ownership, and the last checks cover password storage and the include allow list."),
))

MODULE = MOD("Security Review and Final Assessment",
             "Systematic security review, hardening and deployment, testing and code quality, and the final assessment covering the whole course.",
             [L1, L2, L3], practice, quiz, assignment,
             concepts_title="Security review and hardening",
             concepts_desc="Finding and fixing vulnerabilities, secure configuration, logging, testing and next steps.")
