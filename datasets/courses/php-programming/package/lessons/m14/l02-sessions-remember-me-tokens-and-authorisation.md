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

#### Example: Remember-me tokens with selector and hashed validator

```php
<?php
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
```

Expected output:

```text
Cookie length: 81
Stored tokens: 1
Valid cookie -> user 42
Rotated, stored tokens: 1
Old cookie replayed -> NULL
Forged validator -> NULL
Stored tokens after forgery: 0
Malformed cookie -> NULL
```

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

#### Example: Permissions, roles and ownership checks

```php
<?php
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
```

Expected output:

```text
Vic  viewer  post.read=yes post.create=no post.delete=no edit#10=no edit#11=no
Ana  author  post.read=yes post.create=yes post.delete=no edit#10=yes edit#11=no
Eli  editor  post.read=yes post.create=yes post.delete=yes edit#10=yes edit#11=yes
Gus  guest   post.read=no post.create=no post.delete=no edit#10=no edit#11=no
```

- `ROLE_PERMISSIONS` maps each role to the permissions it grants. Code elsewhere asks `can($user, 'post.delete')`
  and never compares role names directly.
- `?? []` makes an unknown role (`guest`) hold no permissions at all: deny by default.
- `post.update` is special: editors may update any post, authors only posts where `author_id` equals their own
  id. The `$post` argument is required for that check, and a missing post means "no".
- `in_array(..., true)` uses strict comparison, so a value like `0` or `'1'` can never accidentally match.
- `printf("%-4s %-7s %s\n", ...)` left-aligns the name in 4 columns and the role in 7, which lines up the table.
