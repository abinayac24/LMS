## Learning objectives

By the end of this lesson you will be able to:

- show how SQL injection works and remove it with prepared statements,
- handle dynamic identifiers (sort columns, directions) with allow-lists,
- validate input with allow-lists, `filter_var()` and regular expressions,
- check uploaded files safely, keep secrets out of source code and send basic security headers,
- name the categories of the OWASP Top 10 and map them to defences from this course.

## SQL injection

SQL injection happens when user input is pasted into the text of an SQL statement. The database cannot tell
where your SQL ends and the user's data begins, so specially crafted input changes the query itself.

```php
// VULNERABLE
$sql = "SELECT * FROM accounts WHERE username = '$username'";
```

With `$username = "x' OR '1'='1"` the statement becomes `... WHERE username = 'x' OR '1'='1'`, which is true
for every row. Other payloads can read other tables with `UNION SELECT`, or, with drivers that allow several
statements, modify data.

### The fix: prepared statements

```php
$stmt = $pdo->prepare('SELECT * FROM accounts WHERE username = :username');
$stmt->execute(['username' => $username]);
```

The SQL text is sent and parsed first; the value is sent separately and is only ever treated as data. This is
the complete fix for **values**. Escaping functions and "removing quotes" are not reliable substitutes.

Placeholders cannot stand for **identifiers** (table or column names) or keywords such as `ASC`/`DESC`. When a
user chooses a sort order, map their choice through an **allow-list** of known-good SQL fragments, as the
first example shows.

Also run your application with a database account that has only the privileges it needs (no `DROP`, no access
to other databases), so a mistake has a smaller blast radius.

## Input validation

Validation answers "is this value acceptable for this field?" and is about correctness as much as security.

- **Validate on the server**, always. HTML `required`, `maxlength` and JavaScript checks are conveniences.
- **Prefer allow-lists** ("country must be one of IN, GB, US, DE") over block-lists ("must not contain `<`").
- **Check type, length, range and format**: `filter_var($v, FILTER_VALIDATE_INT, ['options' => [...]])`,
  `FILTER_VALIDATE_EMAIL`, anchored regular expressions such as `/^[a-z0-9_]{3,20}$/`.
- **Validation does not replace escaping.** A valid name such as `O'Brien` must still be escaped in HTML and
  bound as a parameter in SQL.
- Return clear, field-specific messages and keep the user's other input so they can correct it.

## File uploads

Uploads are dangerous because a file is stored on your server and may later be served back.

| Risk | Defence |
|---|---|
| A PHP script uploaded and executed | Store uploads **outside** the web root, or in a folder where PHP execution is disabled |
| Fake file type (`shell.png` containing PHP) | Check the real content with `finfo`, not the client-supplied `$_FILES['x']['type']` |
| Path tricks in the name (`../../index.php`) | Never use the original name; generate your own (`bin2hex(random_bytes(16)) . '.png'`) |
| Huge files | Check `size` in PHP and set `upload_max_filesize`/`post_max_size` in `php.ini` |
| Overwriting other users' files | Generated names, per-user folders, database records of ownership |

Move the file with `move_uploaded_file($_FILES['avatar']['tmp_name'], $target)`, which also verifies that the
file really came from an upload.

## Secrets and configuration

- Keep database passwords, API keys and signing keys **out of source code** and out of Git. Read them from
  environment variables (`getenv('DB_PASSWORD')`) or a config file stored outside the web root and listed in
  `.gitignore`.
- In production set `display_errors=Off` and `log_errors=On`: error pages must not show paths, SQL or stack
  traces to visitors.
- Keep PHP and Composer dependencies up to date; `composer audit` reports known vulnerable packages.

## Security headers

Headers tell the browser to apply extra protections:

```php
header('Content-Security-Policy: default-src \'self\'');   // block inline and third-party scripts
header('X-Content-Type-Options: nosniff');                   // do not guess content types
header('X-Frame-Options: DENY');                             // no framing (clickjacking)
header('Referrer-Policy: strict-origin-when-cross-origin');
header('Strict-Transport-Security: max-age=31536000');       // HTTPS only, once HTTPS works
```

## The OWASP Top 10 (2021 edition) in one table

OWASP publishes a list of the most critical web application risk categories and revises it every few years.

| Category | Where this course addresses it |
|---|---|
| A01 Broken Access Control | Permission and ownership checks on every request (Lesson 2) |
| A02 Cryptographic Failures | HTTPS, `password_hash()`, no home-made crypto |
| A03 Injection (SQL, XSS, commands) | Prepared statements, output escaping |
| A04 Insecure Design | Threat-thinking before coding: lockouts, token rotation |
| A05 Security Misconfiguration | `display_errors` off, headers, upload folders |
| A06 Vulnerable and Outdated Components | `composer audit`, updates |
| A07 Identification and Authentication Failures | Login throttling, session regeneration |
| A08 Software and Data Integrity Failures | `composer.lock`, verified packages, never `unserialize()` user input |
| A09 Security Logging and Monitoring Failures | Log logins, lockouts and permission refusals |
| A10 Server-Side Request Forgery | Allow-list hosts before your server fetches a user-supplied URL |

## Common mistakes

- Building SQL with string concatenation "just for this one admin page".
- Binding a column name as a parameter and wondering why sorting does nothing.
- Trusting `$_FILES['file']['type']` or the file extension alone.
- Committing `.env` or `config.php` with real passwords.
- Leaving `display_errors=On` on a public server.

#### Example: SQL injection and its fix

```php
<?php
declare(strict_types=1);

$db = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$db->exec('CREATE TABLE accounts (id INTEGER PRIMARY KEY, username TEXT NOT NULL, balance INTEGER NOT NULL)');
$db->exec("INSERT INTO accounts (username, balance) VALUES ('asha', 120), ('ben', 75), ('chen', 300)");

function find_unsafe(PDO $db, string $username): array
{
    $sql = "SELECT username, balance FROM accounts WHERE username = '$username'";
    echo "  SQL sent: $sql" . PHP_EOL;
    return $db->query($sql)->fetchAll();
}

function find_safe(PDO $db, string $username): array
{
    $stmt = $db->prepare('SELECT username, balance FROM accounts WHERE username = :username');
    $stmt->execute(['username' => $username]);
    return $stmt->fetchAll();
}

function list_accounts(PDO $db, string $sort): array
{
    $allowed = ['name' => 'username ASC', 'balance' => 'balance DESC'];
    $orderBy = $allowed[$sort] ?? $allowed['name'];
    return $db->query("SELECT username FROM accounts ORDER BY $orderBy")->fetchAll(PDO::FETCH_COLUMN);
}

$attack = "x' OR '1'='1";

$rows = find_unsafe($db, 'ben');
echo 'Unsafe, normal input: ' . count($rows) . ' row(s)' . PHP_EOL;
$rows = find_unsafe($db, $attack);
echo 'Unsafe, attack input: ' . count($rows) . ' row(s)' . PHP_EOL;

echo 'Safe, normal input: ' . count(find_safe($db, 'ben')) . ' row(s)' . PHP_EOL;
echo 'Safe, attack input: ' . count(find_safe($db, $attack)) . ' row(s)' . PHP_EOL;

echo 'Sorted by balance: ' . implode(', ', list_accounts($db, 'balance')) . PHP_EOL;
echo 'Malicious sort: ' . implode(', ', list_accounts($db, 'balance; DROP TABLE accounts')) . PHP_EOL;
echo 'Accounts left: ' . $db->query('SELECT COUNT(*) FROM accounts')->fetchColumn() . PHP_EOL;
```

Expected output:

```text
  SQL sent: SELECT username, balance FROM accounts WHERE username = 'ben'
Unsafe, normal input: 1 row(s)
  SQL sent: SELECT username, balance FROM accounts WHERE username = 'x' OR '1'='1'
Unsafe, attack input: 3 row(s)
Safe, normal input: 1 row(s)
Safe, attack input: 0 row(s)
Sorted by balance: chen, asha, ben
Malicious sort: asha, ben, chen
Accounts left: 3
```

- `find_unsafe()` pastes the input into the SQL text and prints the statement it sends. With normal input it
  works, which is why this bug survives testing.
- The attack input closes the quote and adds `OR '1'='1'`: all three accounts are returned to a visitor who
  knows no username at all.
- `find_safe()` uses a named placeholder. The attack string is compared as a literal username, matches nothing,
  and returns 0 rows.
- `list_accounts()` cannot bind `ORDER BY` with a placeholder, so it looks the user's choice up in `$allowed`.
  Anything unknown, including an injection attempt, falls back to sorting by name. The table is untouched.

#### Example: Validating form input and checking an upload

```php
<?php
declare(strict_types=1);

function validate_signup(array $input): array
{
    $errors = [];
    $username = trim((string) ($input['username'] ?? ''));
    if (preg_match('/^[a-z0-9_]{3,20}$/', $username) !== 1) {
        $errors['username'] = 'use 3-20 lowercase letters, digits or _';
    }
    $age = filter_var($input['age'] ?? null, FILTER_VALIDATE_INT,
        ['options' => ['min_range' => 13, 'max_range' => 120]]);
    if ($age === false) {
        $errors['age'] = 'must be a whole number from 13 to 120';
    }
    if (!in_array($input['country'] ?? '', ['IN', 'GB', 'US', 'DE'], true)) {
        $errors['country'] = 'choose a country from the list';
    }
    return $errors;
}

function check_upload(array $file): string
{
    if ($file['error'] !== UPLOAD_ERR_OK) {
        return 'rejected: upload error ' . $file['error'];
    }
    if ($file['size'] > 2_000_000) {
        return 'rejected: larger than 2 MB';
    }
    $allowed = ['png' => 'image/png', 'jpg' => 'image/jpeg', 'pdf' => 'application/pdf'];
    $extension = strtolower(pathinfo($file['name'], PATHINFO_EXTENSION));
    if (!isset($allowed[$extension])) {
        return "rejected: .$extension files are not allowed";
    }
    $realType = (new finfo(FILEINFO_MIME_TYPE))->file($file['tmp_name']);
    if ($realType !== $allowed[$extension]) {
        return "rejected: content is $realType";
    }
    return "accepted as $realType";
}

$forms = [
    ['username' => 'asha_k', 'age' => '29', 'country' => 'IN'],
    ['username' => 'A<script>', 'age' => '9', 'country' => 'XX'],
    ['username' => 'bo', 'age' => '30.5'],
];
foreach ($forms as $i => $form) {
    $errors = validate_signup($form);
    echo "Form $i: " . ($errors === [] ? 'valid' : json_encode($errors)) . PHP_EOL;
}

$dir = sys_get_temp_dir() . '/upload-demo';
@mkdir($dir);
file_put_contents("$dir/a", base64_decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=='));
file_put_contents("$dir/b", "<?php system(\$_GET['cmd']); ?>\n");

$uploads = [
    ['name' => 'avatar.PNG', 'type' => 'image/png', 'size' => filesize("$dir/a"), 'tmp_name' => "$dir/a", 'error' => UPLOAD_ERR_OK],
    ['name' => 'photo.png', 'type' => 'image/png', 'size' => filesize("$dir/b"), 'tmp_name' => "$dir/b", 'error' => UPLOAD_ERR_OK],
    ['name' => 'tool.exe', 'type' => 'image/png', 'size' => 1200, 'tmp_name' => "$dir/b", 'error' => UPLOAD_ERR_OK],
    ['name' => 'scan.pdf', 'type' => 'application/pdf', 'size' => 5_000_000, 'tmp_name' => "$dir/b", 'error' => UPLOAD_ERR_OK],
    ['name' => '', 'type' => '', 'size' => 0, 'tmp_name' => '', 'error' => UPLOAD_ERR_NO_FILE],
];
foreach ($uploads as $file) {
    echo str_pad($file['name'] === '' ? '(none)' : $file['name'], 12) . check_upload($file) . PHP_EOL;
}
```

Expected output:

```text
Form 0: valid
Form 1: {"username":"use 3-20 lowercase letters, digits or _","age":"must be a whole number from 13 to 120","country":"choose a country from the list"}
Form 2: {"username":"use 3-20 lowercase letters, digits or _","age":"must be a whole number from 13 to 120","country":"choose a country from the list"}
avatar.PNG  accepted as image/png
photo.png   rejected: content is text/x-php
tool.exe    rejected: .exe files are not allowed
scan.pdf    rejected: larger than 2 MB
(none)      rejected: upload error 4
```

- `validate_signup()` collects one message per field. The username must match an **anchored** pattern
  (`^...$`), so `A<script>` fails as a whole rather than being "cleaned".
- `filter_var(..., FILTER_VALIDATE_INT, ...)` returns the integer or `false`. `'9'` is below the range and
  `'30.5'` is not an integer. A missing `country` falls back to `''`, which is not in the allow-list.
- The upload arrays have the same shape as an entry of `$_FILES`. Two temporary files are created: a real
  1x1 PNG image (decoded from base64) and a PHP script.
- `check_upload()` checks the error code, the size, the extension against an allow-list (lower-cased, so `.PNG`
  works) and then the **actual content** with `finfo`. The script named `photo.png` claims `image/png` in its
  `type` field, but `finfo` detects PHP source and it is rejected.
- `UPLOAD_ERR_NO_FILE` has the value 4. In a real handler you would finally call `move_uploaded_file()` with a
  name you generate yourself.
