## Learning objectives

By the end of this lesson you will be able to:

- explain why passwords must be hashed with a slow, salted algorithm and never stored as plain text or MD5,
- use `password_hash()`, `password_verify()`, `password_needs_rehash()` and `password_get_info()`,
- build a registration and login service on top of PDO with prepared statements,
- give login errors that do not reveal which accounts exist, and slow down password guessing.

## Authentication versus authorisation

Two words are often confused:

| Term | Question it answers | Example |
|---|---|---|
| **Authentication** | *Who are you?* | Checking an email address and password, a one-time code, a passkey |
| **Authorisation** | *What are you allowed to do?* | Only editors may delete posts; users may edit only their own profile |

This lesson is about authentication. The next lesson adds sessions and authorisation on top of it.

## Why plain hashing is not enough

A database is eventually copied, leaked or backed up somewhere less protected than production. If it holds
plain-text passwords, every user is compromised at once, and because people reuse passwords, so are their
accounts on other sites. Storing a fast hash such as `md5($password)` or `sha1($password)` is only slightly
better: a modern graphics card computes billions of MD5 hashes per second, so common passwords are recovered
almost immediately, and identical passwords produce identical hashes, which reveals who shares a password.

A password hash for storage needs three properties:

1. **A unique random salt per password**, so equal passwords produce different hashes and precomputed tables
   are useless.
2. **A deliberately slow algorithm with a tunable cost**, so each guess is expensive for an attacker.
3. **A self-describing format**, so the algorithm, cost and salt are stored with the hash and can be upgraded later.

PHP's password API gives you all three with two functions. You never generate salts yourself.

## The password API

```php
$hash = password_hash($plainPassword, PASSWORD_DEFAULT);   // store this string (VARCHAR(255))
$ok   = password_verify($plainPassword, $hash);            // true or false
```

| Function | Purpose |
|---|---|
| `password_hash($password, $algo, $options)` | Creates a salted hash. `PASSWORD_DEFAULT` is currently bcrypt; `PASSWORD_ARGON2ID` is available when PHP is built with Argon2 support. |
| `password_verify($password, $hash)` | Re-hashes the candidate with the salt and cost stored in `$hash` and compares in constant time. |
| `password_needs_rehash($hash, $algo, $options)` | Returns `true` when the stored hash uses an older algorithm or cost than you now want. |
| `password_get_info($hash)` | Returns the algorithm name and options stored in a hash. |

A bcrypt hash looks like `$2y$10$` followed by 53 characters: `2y` is the bcrypt variant, `10` is the cost
(2 to the power 10 rounds), then the 22-character salt and the 31-character hash. Always store the whole
string in a column of at least 255 characters so a future, longer algorithm still fits.

Bcrypt only uses the first 72 bytes of a password. That is rarely a problem for typed passwords, but do not
pre-hash or concatenate secrets in front of the password, which can push the user's part past the limit.

### Upgrading hashes over time

Hardware gets faster, so the cost should go up over the years. You cannot re-hash stored hashes (you do not know
the passwords), but you can do it at the one moment you do know the password: a successful login.

```php
if (password_verify($password, $user['password_hash'])) {
    if (password_needs_rehash($user['password_hash'], PASSWORD_DEFAULT, ['cost' => 12])) {
        $newHash = password_hash($password, PASSWORD_DEFAULT, ['cost' => 12]);
        // UPDATE users SET password_hash = :hash WHERE id = :id
    }
}
```

## A registration and login service

A login system is a small amount of code, but each line matters. The service below keeps all SQL in prepared
statements (Module 13), normalises email addresses, enforces a minimum length, and counts failed logins so
that an account locks after repeated wrong guesses.

### Rules worth copying

- **Normalise identifiers** (`strtolower(trim($email))`) both when registering and when logging in, otherwise
  `Asha@Example.com` and `asha@example.com` become two accounts.
- **Validate on the server** with `filter_var($email, FILTER_VALIDATE_EMAIL)`; browser validation can be skipped.
- **Prefer length over complexity rules.** A long passphrase is stronger than `P@ssw0rd`. Many guidelines
  ask for at least 8 characters and allow up to 64 or more; this course uses 10. Rejecting very common
  passwords is more useful than demanding symbols.
- **Same message for "no such user" and "wrong password".** Different messages let an attacker discover
  which emails are registered (user enumeration).
- **Throttle guesses.** Count failures per account (and in real systems also per IP address) and lock or
  delay after a limit. A locked account should be unlockable through a password reset or by an administrator.
- **Unique constraint in the database.** The `UNIQUE` index on `email` is the real guarantee against duplicates;
  the `SELECT` before the `INSERT` only provides a friendly message.

## Common mistakes

- Comparing `password_hash($input) === $storedHash`. A new random salt makes every hash different, so this is
  never true. Always use `password_verify()`.
- Storing `md5()`, `sha1()` or `hash('sha256', ...)` of a password. These are fast general-purpose hashes.
- A `VARCHAR(60)` column for the hash. It fits bcrypt today but truncates longer future formats.
- Telling the visitor "this email is not registered" on the login form.
- Logging request bodies that contain passwords, or emailing passwords to users.
- Trimming or otherwise changing the password itself. Users may deliberately use spaces.

#### Example: Hashing and verifying a password

```php
<?php
declare(strict_types=1);

$password = 'correct horse battery';
$hash = password_hash($password, PASSWORD_DEFAULT);

echo 'Prefix: ' . substr($hash, 0, 4) . PHP_EOL;
echo 'Length: ' . strlen($hash) . PHP_EOL;
echo 'Right password: ' . var_export(password_verify($password, $hash), true) . PHP_EOL;
echo 'Wrong password: ' . var_export(password_verify('Correct horse battery', $hash), true) . PHP_EOL;

$second = password_hash($password, PASSWORD_DEFAULT);
echo 'Same hash twice: ' . var_export($hash === $second, true) . PHP_EOL;
echo 'Second also verifies: ' . var_export(password_verify($password, $second), true) . PHP_EOL;

$info = password_get_info($hash);
echo 'Algorithm: ' . $info['algoName'] . PHP_EOL;
echo 'Cost: ' . $info['options']['cost'] . PHP_EOL;
echo 'Needs rehash at cost 12: '
    . var_export(password_needs_rehash($hash, PASSWORD_DEFAULT, ['cost' => 12]), true) . PHP_EOL;
```

Expected output:

```text
Prefix: $2y$
Length: 60
Right password: true
Wrong password: false
Same hash twice: false
Second also verifies: true
Algorithm: bcrypt
Cost: 10
Needs rehash at cost 12: true
```

- `password_hash()` creates a bcrypt hash. The hash itself is random, so the program prints only its prefix
  and length, never the hash.
- `password_verify()` is case-sensitive: `Correct` with a capital C does not match.
- Hashing the same password twice gives two different strings (different salts), yet both verify. This is why
  you cannot look a user up by their password hash.
- `password_get_info()` reads the algorithm and cost from the stored string. PHP 8.3 uses cost 10 by default
  (PHP 8.4 raised the default to 12), so asking for cost 12 makes `password_needs_rehash()` return `true`.

#### Example: Registration and login service with lockout

```php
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
```

Expected output:

```text
register: registered user #1
register: email already registered
register: invalid email
register: password too short
login: welcome, user #1
login: invalid email or password
wrong guess 1: invalid email or password
wrong guess 2: invalid email or password
wrong guess 3: invalid email or password
correct after lock: account locked, reset your password
```

- The `users` table has a `UNIQUE` email and a `failed_logins` counter. SQLite in memory keeps the example
  self-contained; with MySQL only the DSN changes (Module 13).
- `register()` normalises the email, validates it, enforces a minimum length and checks for an existing
  account before inserting the `password_hash()` result. Every value reaches SQL through a `?` placeholder.
- The second registration differs only in letter case, and is correctly refused.
- `login()` normalises the same way, so `' ASHA@example.com '` finds user 1.
- An unknown email and a wrong password both answer `invalid email or password`.
- Each wrong password increments `failed_logins`; after three, even the correct password is refused until the
  account is reset. A successful login sets the counter back to 0.
- One weakness remains: when the email does not exist the function returns faster than when it has to run
  `password_verify()`. Careful systems call `password_verify()` against a dummy hash in that branch too, so the
  response time does not reveal which accounts exist.
