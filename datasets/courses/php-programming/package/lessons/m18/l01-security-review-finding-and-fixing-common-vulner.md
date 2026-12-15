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

#### Example: SQL injection: vulnerable vs fixed

```php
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
```

Expected output:

```text
normal, vulnerable: [{"email":"asha@school.test","role":"requester"}]
attack, vulnerable: 2 rows leaked
attack, safe: 0 rows
normal, safe: [{"email":"asha@school.test","role":"requester"}]
```

The attack changes the meaning of the concatenated query so that the condition is always true and every user is returned. With a bound parameter the same text is just a value that matches no email.

#### Example: Broken access control: the IDOR fix

```php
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
```

Expected output:

```text
vulnerable, own invoice: {"id":1,"owner":10,"total":120}
vulnerable, invoice 2: {"id":2,"owner":11,"total":999}
safe, invoice 2: null
safe, missing invoice: null
safe, admin reads 2: {"id":2,"owner":11,"total":999}
```

Changing the id in the URL is enough to read somebody else's invoice in the vulnerable version. The safe version checks ownership on every read and gives the same answer for missing and foreign records.

#### Example: Safe file upload checks

```php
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
```

Expected output:

```text
{"ok":true,"problems":[],"stored_as_ext":"png"}
{"ok":false,"problems":["type text\/x-php not allowed"],"stored_as_ext":null}
{"ok":false,"problems":["type text\/x-php not allowed"],"stored_as_ext":null}
{"ok":true,"problems":[],"stored_as_ext":"txt"}
{"ok":false,"problems":["size out of range","type application\/x-empty not allowed"],"stored_as_ext":null}
```

The content, not the file name or the client's declared type, decides. A PHP script renamed to `.png` is rejected because its content is not an image, and accepted files are stored under a random name with a known extension.

## Common mistakes

- Treating data from the database as safe for HTML output.
- Validating only in JavaScript.
- Checking authentication but not ownership of the record.
- Trusting `$_FILES['f']['type']` or the original file name.
- Using `unserialize` on cookies or request data.
- Printing exception messages to the user.
