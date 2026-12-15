"""PHP-101 Module 8: Sessions, cookies, CSRF protection and flash messages."""

from h import A, C, L, MOD, Q, links

L1 = L("Cookies and the Stateless Web", 40, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain why HTTP is stateless and how cookies add memory to it,
- create, read and delete cookies and set their security attributes,
- decide what may be stored in a cookie and what must stay on the server,
- build a `Set-Cookie` header value correctly and read the `$_COOKIE` array.

## HTTP forgets

Every HTTP request is independent: the server answers it and forgets it. Nothing in the protocol links a login request to the page you open a second later. Web applications solve this with **cookies**. A cookie is a small name/value pair that the server hands to the browser in a `Set-Cookie` response header; from then on the browser sends it back in a `Cookie` request header with every request to that site until it expires. PHP parses the incoming header into `$_COOKIE`.

## Setting a cookie

`setcookie()` queues a `Set-Cookie` header, so it must be called **before any output** (headers cannot be changed after the body starts). Since PHP 7.3 it accepts an options array, which is the clearest form:

```php
setcookie('theme', 'dark', [
    'expires'  => time() + 86400 * 30,
    'path'     => '/',
    'secure'   => true,       // only over HTTPS
    'httponly' => true,       // not readable from JavaScript
    'samesite' => 'Lax',      // not sent on most cross-site sub-requests
]);
```

The new value is **not** visible in `$_COOKIE` during the same request: `$_COOKIE` reflects what the browser sent. To delete a cookie send it again with an expiry in the past.

## Security attributes

| Attribute | Purpose |
|---|---|
| `Expires` / `Max-Age` | without it the cookie is a session cookie that disappears when the browser closes |
| `Path`, `Domain` | which URLs receive the cookie |
| `Secure` | the browser sends the cookie only over HTTPS |
| `HttpOnly` | JavaScript cannot read it, which limits the damage of an XSS bug |
| `SameSite` | `Lax` or `Strict` stop the cookie being attached to cross-site requests, a defence against CSRF |

## What belongs in a cookie

Anything in a cookie is controlled by the user: they can read it, edit it, delete it and send it from another machine. Cookies are therefore good for harmless preferences (theme, language, a "seen the banner" flag) and for an opaque **identifier** that points at data stored on the server (sessions, next lesson). They are never the place for roles, prices, permissions or personal data, unless the value is cryptographically signed and the application verifies the signature.

## Signed values

If a value must survive in the browser but must not be changed, append an HMAC: `hash_hmac('sha256', $value, $secret)`. On the next request recompute the HMAC and compare it with `hash_equals()`. This proves integrity (the value was not edited) but does not hide the value.
""", code=[
    C("Building a Set-Cookie header and reading the Cookie header", r"""
<?php
declare(strict_types=1);

function set_cookie_header(string $name, string $value, array $o = []): string
{
    $parts = [rawurlencode($name) . '=' . rawurlencode($value)];
    if (isset($o['max_age'])) { $parts[] = 'Max-Age=' . $o['max_age']; }
    $parts[] = 'Path=' . ($o['path'] ?? '/');
    if ($o['secure'] ?? false) { $parts[] = 'Secure'; }
    if ($o['httponly'] ?? false) { $parts[] = 'HttpOnly'; }
    if (isset($o['samesite'])) { $parts[] = 'SameSite=' . $o['samesite']; }
    return 'Set-Cookie: ' . implode('; ', $parts);
}

function parse_cookie_header(string $header): array
{
    $cookies = [];
    foreach (explode(';', $header) as $pair) {
        [$k, $v] = array_pad(explode('=', trim($pair), 2), 2, '');
        if ($k !== '') { $cookies[rawurldecode($k)] = rawurldecode($v); }
    }
    return $cookies;
}

echo set_cookie_header('theme', 'dark mode', ['max_age' => 2592000, 'secure' => true, 'httponly' => true, 'samesite' => 'Lax']), "\n";
print_r(parse_cookie_header('theme=dark%20mode; lang=en; empty='));
""", r"""
Set-Cookie: theme=dark%20mode; Max-Age=2592000; Path=/; Secure; HttpOnly; SameSite=Lax
Array
(
    [theme] => dark mode
    [lang] => en
    [empty] => 
)
""", "This is what `setcookie()` sends and what PHP puts into `$_COOKIE`, written by hand so you can see the wire format. Spaces are percent-encoded. Because the command line has no browser, the real `setcookie()` call cannot be demonstrated with output here."),
    C("A signed cookie value", r"""
<?php
declare(strict_types=1);

const SECRET = 'change-me-in-production-use-a-long-random-key';

function sign(string $value): string
{
    return $value . '.' . hash_hmac('sha256', $value, SECRET);
}

function verify(string $signed): ?string
{
    $pos = strrpos($signed, '.');
    if ($pos === false) { return null; }
    $value = substr($signed, 0, $pos);
    $mac = substr($signed, $pos + 1);
    return hash_equals(hash_hmac('sha256', $value, SECRET), $mac) ? $value : null;
}

$cookie = sign('lang=hi');
echo $cookie, "\n";
var_dump(verify($cookie));
var_dump(verify(str_replace('hi', 'en', $cookie)));   // edited by the user
var_dump(verify('no-signature'));
""", r"""
lang=hi.e037fbbe14396ec66cff8177613ea6a02b8acccd1ed1ce329d89a0c348e2128f
string(7) "lang=hi"
NULL
NULL
""", "The HMAC proves that the value was written by the server. Editing the value invalidates the signature, and `hash_equals` compares without leaking timing information. The secret must be long, random and kept out of the repository."),
    C("Remember-me preferences with safe defaults", r"""
<?php
declare(strict_types=1);

const ALLOWED_THEMES = ['light', 'dark'];

function theme_from_cookies(array $cookies): string
{
    $theme = $cookies['theme'] ?? 'light';
    return in_array($theme, ALLOWED_THEMES, true) ? $theme : 'light';
}

echo theme_from_cookies(['theme' => 'dark']), "\n";
echo theme_from_cookies([]), "\n";
echo theme_from_cookies(['theme' => '<script>']), "\n";
""", r"""
dark
light
light
""", "Even a harmless cookie is validated against an allow list before use, because the user can set it to anything."),
], after=r"""
## Common mistakes

- Calling `setcookie()` after output has started ("headers already sent").
- Expecting the new cookie to appear in `$_COOKIE` in the same request.
- Storing roles, prices or personal data in a cookie.
- Forgetting `Secure`, `HttpOnly` and `SameSite` for cookies that matter.
- Using `unserialize()` on cookie data, which can run attacker-controlled code. Use JSON and validate it.
""", links=links("setcookie", "mdn_cookies", "hash_equals"))

L2 = L("Sessions: Login State on the Server", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain how a session id cookie links requests to data stored on the server,
- use `session_start()`, `$_SESSION` and `session_destroy()` correctly,
- configure session cookies securely and regenerate the id at login,
- implement login and logout state and an idle timeout.

## How sessions work

A **session** keeps data about one visitor on the server, indexed by a long random **session id**. The only thing sent to the browser is a cookie (named `PHPSESSID` by default) that contains that id. When the next request arrives, `session_start()` reads the cookie, loads the stored data and fills `$_SESSION`; at the end of the request PHP writes the data back. Because the data stays on the server, a user cannot read or change it, which makes sessions the right place for "who is logged in".

`session_start()` must be called before any output because it may send a cookie header. Call it once at the top of every script that needs the session, preferably from a shared bootstrap file.

## Using $_SESSION

`$_SESSION` is an ordinary array: assign keys to store data (`$_SESSION['user_id'] = 42;`), read them with `??`, remove one with `unset($_SESSION['user_id'])`. To log out completely: empty the array, delete the session cookie, and call `session_destroy()`.

## Secure session handling

- Configure the cookie before starting: `session_set_cookie_params(['lifetime' => 0, 'path' => '/', 'secure' => true, 'httponly' => true, 'samesite' => 'Lax'])`.
- **Regenerate the id at login** with `session_regenerate_id(true)`. This defeats *session fixation*, where an attacker plants a known id in the victim's browser before the victim logs in.
- Never put the session id in the URL (`session.use_only_cookies` is on by default).
- Apply an **idle timeout**: store `last_activity` in the session and refuse stale sessions.
- Store only what you need (an id, not a full user record) so permission changes take effect immediately.

## Custom storage

By default PHP keeps one file per session in a temporary folder. For several servers you store sessions in a shared database or Redis by implementing `SessionHandlerInterface` and calling `session_set_save_handler()`. The example below uses a small in-memory handler so the full life cycle can run on the command line.
""", code=[
    C("A complete session life cycle with an in-memory handler", r"""
<?php
declare(strict_types=1);

ob_start();   // buffer output so the "headers already sent" rule does not interfere in this demo

final class MemoryHandler implements SessionHandlerInterface
{
    public static array $store = [];
    public function open(string $path, string $name): bool { return true; }
    public function close(): bool { return true; }
    public function read(string $id): string|false { return self::$store[$id] ?? ''; }
    public function write(string $id, string $data): bool { self::$store[$id] = $data; return true; }
    public function destroy(string $id): bool { unset(self::$store[$id]); return true; }
    public function gc(int $max): int|false { return 0; }
}

session_set_save_handler(new MemoryHandler(), true);
session_id('demo-session-id-0001');      // a browser would supply this through the cookie
session_start();
$_SESSION['user_id'] = 42;
$_SESSION['name'] = 'Asha';
session_write_close();
echo 'stored: ', MemoryHandler::$store['demo-session-id-0001'], "\n";

// a later request with the same id
session_id('demo-session-id-0001');
session_start();
echo 'welcome back, ', $_SESSION['name'], ' (user ', $_SESSION['user_id'], ")\n";
$_SESSION = [];
session_destroy();
echo 'sessions left: ', count(MemoryHandler::$store), "\n";
ob_end_flush();
""", r"""
stored: user_id|i:42;name|s:4:"Asha";
welcome back, Asha (user 42)
sessions left: 0
""", "PHP serialises `$_SESSION` into one string and hands it to the handler's `write`. The second `session_start()` with the same id reads it back. `session_destroy()` calls `destroy`, leaving no stored data."),
    C("Login, logout and idle timeout as functions", r"""
<?php
declare(strict_types=1);

const IDLE_LIMIT = 900;   // 15 minutes

function login(array &$session, int $userId, int $now): void
{
    $session = ['user_id' => $userId, 'last_activity' => $now];   // fresh data (the id is regenerated too)
}

function current_user(array &$session, int $now): ?int
{
    if (!isset($session['user_id'], $session['last_activity'])) { return null; }
    if ($now - $session['last_activity'] > IDLE_LIMIT) {
        $session = [];                                           // expired
        return null;
    }
    $session['last_activity'] = $now;
    return $session['user_id'];
}

$session = [];
var_dump(current_user($session, 1000));
login($session, 7, 1000);
var_dump(current_user($session, 1600));      // 10 minutes later: still valid
var_dump(current_user($session, 2600));      // 16 minutes after the last request: expired
var_dump($session);
""", r"""
NULL
int(7)
NULL
array(0) {
}
""", "The state is passed by reference so the functions can be tested with a plain array and a fake clock. Every valid request refreshes `last_activity`, so the 15 minutes count from the last use."),
    C("Secure session cookie parameters", r"""
<?php
declare(strict_types=1);

session_set_cookie_params([
    'lifetime' => 0,
    'path' => '/',
    'secure' => true,
    'httponly' => true,
    'samesite' => 'Lax',
]);
$p = session_get_cookie_params();
echo 'secure=', var_export($p['secure'], true), ' httponly=', var_export($p['httponly'], true), ' samesite=', $p['samesite'], "\n";
echo 'use_only_cookies=', ini_get('session.use_only_cookies'), "\n";
""", r"""
secure=true httponly=true samesite=Lax
use_only_cookies=1
""", "These parameters must be set before `session_start()`. The cookie then carries `Secure`, `HttpOnly` and `SameSite=Lax`."),
], after=r"""
## Common mistakes

- Output before `session_start()`, which makes the cookie header fail.
- Not regenerating the session id when the privilege level changes (login, logout, role change).
- Keeping the session cookie for years or without `HttpOnly` and `Secure`.
- Storing large objects or passwords in `$_SESSION`.
- Forgetting that two parallel requests of the same session are serialised by the default file handler (lock); release it early with `session_write_close()` in long scripts.
""", links=links("session", "session_security", "session_regen", "owasp_session"))

L3 = L("CSRF Tokens and Flash Messages", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain how a cross-site request forgery attack abuses cookies,
- generate, embed and verify an anti-CSRF token stored in the session,
- implement flash messages that survive exactly one redirect,
- combine the Post/Redirect/Get pattern with flash messages for user feedback.

## What CSRF is

Browsers attach cookies to every request to a site, whoever caused the request. An attacker page can therefore contain a hidden form that posts to `https://bank.example/transfer`; when a logged-in victim visits it, the browser sends the victim's session cookie and the bank cannot tell the request from a genuine one. This is **cross-site request forgery**. The attacker cannot read the response but can trigger state-changing actions.

## Defences

1. **SameSite cookies** (`Lax` or `Strict`) stop the browser sending the cookie on most cross-site POST requests. This is a strong second layer, but not every browser and scenario is covered.
2. **Synchroniser token**: generate a random value, store it in the session and embed it in every form as a hidden field. On POST compare the submitted value with the session value using `hash_equals`. A foreign site cannot know the token because it cannot read your pages.
3. State-changing actions must use POST (or PUT/DELETE), never GET, so that a simple link or image cannot trigger them.

Tokens are created with `bin2hex(random_bytes(32))`, never with `rand()` or `uniqid()`, which are predictable. A token per session is acceptable; one per form is stricter.

## Flash messages

A **flash message** is a notice that is shown once, on the next page, and then deleted: "Profile saved". The standard flow is: handle the POST, store the message in the session, redirect, and let the next page read and clear it. Because the message is removed when read, refreshing the page does not show it again. Escape it on output like any other text.
""", code=[
    C("Generating and verifying a CSRF token", r"""
<?php
declare(strict_types=1);

function csrf_token(array &$session): string
{
    if (empty($session['csrf'])) {
        $session['csrf'] = bin2hex(random_bytes(32));
    }
    return $session['csrf'];
}

function csrf_field(array &$session): string
{
    return '<input type="hidden" name="csrf" value="' . htmlspecialchars(csrf_token($session), ENT_QUOTES, 'UTF-8') . '">';
}

function csrf_valid(array $session, ?string $submitted): bool
{
    return isset($session['csrf'], $submitted) && hash_equals($session['csrf'], $submitted);
}

$session = [];
$field = csrf_field($session);
echo strlen($session['csrf']), " hex characters\n";
echo str_starts_with($field, '<input type="hidden" name="csrf" value="') ? "field ok\n" : "field wrong\n";
var_dump(csrf_valid($session, $session['csrf']));
var_dump(csrf_valid($session, 'forged-token'));
var_dump(csrf_valid($session, null));
var_dump(csrf_valid([], 'anything'));
""", r"""
64 hex characters
field ok
bool(true)
bool(false)
bool(false)
bool(false)
""", "`random_bytes(32)` gives 256 bits, written as 64 hex characters. The token value itself changes with every run, so the example prints only its length. Only the exact stored token passes; a forged, missing or session-less token fails."),
    C("Flash messages that disappear after one read", r"""
<?php
declare(strict_types=1);

function flash(array &$session, string $type, string $message): void
{
    $session['flash'][] = ['type' => $type, 'message' => $message];
}

function take_flashes(array &$session): array
{
    $messages = $session['flash'] ?? [];
    unset($session['flash']);
    return $messages;
}

$session = [];
flash($session, 'success', 'Profile saved.');
flash($session, 'warning', 'Your password expires in 5 days.');

foreach (take_flashes($session) as $f) {
    echo '[', $f['type'], '] ', htmlspecialchars($f['message'], ENT_QUOTES, 'UTF-8'), "\n";
}
echo 'after reading: ', count(take_flashes($session)), " messages\n";
""", r"""
[success] Profile saved.
[warning] Your password expires in 5 days.
after reading: 0 messages
""", "`take_flashes` returns the queued messages and removes them in the same step, so a page refresh shows nothing. The messages are escaped when printed."),
    C("A protected POST handler with Post/Redirect/Get", r"""
<?php
declare(strict_types=1);

function handle_post(array &$session, array $post): string
{
    if (!isset($session['csrf'], $post['csrf']) || !hash_equals($session['csrf'], (string) $post['csrf'])) {
        return '403 Forbidden: invalid CSRF token';
    }
    $name = trim((string) ($post['name'] ?? ''));
    if ($name === '') {
        $session['flash'][] = ['type' => 'error', 'message' => 'Name is required.'];
        return 'redirect: /profile (form again)';
    }
    $session['flash'][] = ['type' => 'success', 'message' => "Saved $name."];
    return 'redirect: /profile';
}

$session = ['csrf' => 'token-123'];
echo handle_post($session, ['name' => 'Ravi']), "\n";
echo handle_post($session, ['name' => '', 'csrf' => 'token-123']), "\n";
echo handle_post($session, ['name' => 'Ravi', 'csrf' => 'token-123']), "\n";
echo json_encode($session['flash']), "\n";
""", r"""
403 Forbidden: invalid CSRF token
redirect: /profile (form again)
redirect: /profile
[{"type":"error","message":"Name is required."},{"type":"success","message":"Saved Ravi."}]
""", "The first call has no token and is rejected before any work is done. The next two pass the check; the second one fails validation and stores an error flash, the third stores a success flash. Every successful handling ends with a redirect."),
], after=r"""
## Common mistakes

- Generating tokens with `rand()`, `mt_rand()` or `uniqid()`.
- Comparing tokens with `==` instead of `hash_equals`.
- Protecting only some forms: every state-changing request needs a check.
- Letting GET requests change data.
- Showing flash messages unescaped.
""", links=links("owasp_csrf", "random_bytes", "hash_equals", "header"))

practice = L("Practice: Cookies, Sessions and CSRF Exercises", 60, r"""
## Learning objectives

- Apply cookie, session and token techniques to exercises of increasing difficulty.
- Recognise the typical session and CSRF bugs and repair them.

## Beginner

**B1.** Write `read_theme(array $cookies): string` that returns `dark` or `light` and defaults to `light` for any other value.

**B2.** Write `visit_count(array &$session): int` that increments and returns a counter stored in the session.

## Intermediate

**I1.** Write `login($session, $users, $name, $password)` that checks credentials against an array of `name => password_hash` using `password_verify`, stores the user id and returns a boolean.

**I2.** Write a cart stored in the session with `add_to_cart`, `remove_from_cart` and `cart_total` functions.

## Advanced

**A1.** Implement a login throttle in the session: after 3 failed attempts within 60 seconds refuse further attempts until the window passes.

## Debugging exercise

```php
echo '<h1>Welcome</h1>';
session_start();
$_SESSION['user'] = $name;
```

**What is wrong?** Output was sent before `session_start()`, so PHP cannot send the session cookie ("headers already sent") and the session is not kept. Call `session_start()` first, before any output, and avoid byte-order marks or blank lines before `<?php`.

## Real-world scenario: shopping cart with CSRF protection

A small shop stores the cart in the session. Adding an item is a POST that must carry a valid CSRF token. Write the handler functions so that a missing token returns an error without touching the cart.
""", code=[
    C("B1/B2 solution", r"""
<?php
declare(strict_types=1);

function read_theme(array $cookies): string
{
    return ($cookies['theme'] ?? '') === 'dark' ? 'dark' : 'light';
}

function visit_count(array &$session): int
{
    $session['visits'] = ($session['visits'] ?? 0) + 1;
    return $session['visits'];
}

echo read_theme(['theme' => 'dark']), ' ', read_theme(['theme' => 'x']), ' ', read_theme([]), "\n";
$s = [];
echo visit_count($s), visit_count($s), visit_count($s), "\n";
""", r"""
dark light light
123
""", "The session array persists between the three calls, exactly as `$_SESSION` does between requests."),
    C("I1/I2 solution: login and cart", r"""
<?php
declare(strict_types=1);

function login(array &$session, array $users, string $name, string $password): bool
{
    if (!isset($users[$name]) || !password_verify($password, $users[$name])) {
        return false;
    }
    $session['user'] = $name;
    return true;
}

function add_to_cart(array &$session, string $sku, int $qty, float $price): void
{
    $cart = $session['cart'][$sku] ?? ['qty' => 0, 'price' => $price];
    $cart['qty'] += $qty;
    $session['cart'][$sku] = $cart;
}

function remove_from_cart(array &$session, string $sku): void
{
    unset($session['cart'][$sku]);
}

function cart_total(array $session): float
{
    $total = 0.0;
    foreach ($session['cart'] ?? [] as $line) { $total += $line['qty'] * $line['price']; }
    return $total;
}

$users = ['asha' => password_hash('s3cret-pass', PASSWORD_DEFAULT)];
$s = [];
var_dump(login($s, $users, 'asha', 'wrong'), login($s, $users, 'asha', 's3cret-pass'), login($s, $users, 'nobody', 'x'));
add_to_cart($s, 'PEN', 3, 1.5);
add_to_cart($s, 'BOOK', 1, 12.0);
add_to_cart($s, 'PEN', 2, 1.5);
echo cart_total($s), "\n";
remove_from_cart($s, 'BOOK');
echo cart_total($s), ' ', json_encode($s['cart']), "\n";
""", r"""
bool(false)
bool(true)
bool(false)
19.5
7.5 {"PEN":{"qty":5,"price":1.5}}
""", "`password_verify` checks a password against a stored hash; unknown users and wrong passwords give the same `false`. The cart merges repeated SKUs: 3 + 2 pens at 1.50 plus one book at 12.00 is 19.50."),
    C("A1 solution: login throttle", r"""
<?php
declare(strict_types=1);

const MAX_ATTEMPTS = 3;
const WINDOW = 60;

function may_try(array &$session, int $now): bool
{
    $attempts = array_filter($session['fails'] ?? [], fn (int $t) => $now - $t < WINDOW);
    $session['fails'] = array_values($attempts);
    return count($attempts) < MAX_ATTEMPTS;
}

function record_failure(array &$session, int $now): void
{
    $session['fails'][] = $now;
}

$s = [];
foreach ([0, 10, 20, 30, 70, 85] as $t) {
    $allowed = may_try($s, $t);
    echo "t=$t ", $allowed ? 'allowed' : 'blocked', "\n";
    if ($allowed) { record_failure($s, $t); }
}
""", r"""
t=0 allowed
t=10 allowed
t=20 allowed
t=30 blocked
t=70 allowed
t=85 allowed
""", "Three failures at 0, 10 and 20 seconds block the attempt at 30. At 70 the failure from second 0 has left the 60-second window, so a slot is free again; at 85 only the failure recorded at 70 still counts."),
    C("Scenario solution: CSRF-protected add to cart", r"""
<?php
declare(strict_types=1);

function add_item(array &$session, array $post): array
{
    if (!isset($session['csrf'], $post['csrf']) || !hash_equals($session['csrf'], (string) $post['csrf'])) {
        return [403, 'Invalid token'];
    }
    $sku = (string) ($post['sku'] ?? '');
    $qty = filter_var($post['qty'] ?? 1, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 10]]);
    if ($sku === '' || $qty === false) {
        return [422, 'Invalid item'];
    }
    $session['cart'][$sku] = ($session['cart'][$sku] ?? 0) + $qty;
    return [200, 'Added'];
}

$s = ['csrf' => 'abc'];
foreach ([['sku' => 'PEN', 'qty' => '2'], ['sku' => 'PEN', 'qty' => '2', 'csrf' => 'abc'], ['sku' => '', 'csrf' => 'abc'], ['sku' => 'PEN', 'qty' => '99', 'csrf' => 'abc']] as $post) {
    [$status, $msg] = add_item($s, $post);
    echo "$status $msg\n";
}
echo json_encode($s['cart']), "\n";
""", r"""
403 Invalid token
200 Added
422 Invalid item
422 Invalid item
{"PEN":2}
""", "Only the second request passes the token check and the validation, so the cart holds 2 pens. The other three return an error status without touching the cart."),
])

quiz = L("Quiz: Cookies, Sessions and CSRF", 20, r"""
## Learning objectives

- Check your understanding of cookies, session security and CSRF defences.
- Explain, in your own words, where each kind of data should live.
""", quiz=[
    Q("mcq", "Where is session data stored by default?", 2,
      "Only the session id travels in the cookie; the data stays on the server.",
      options=["In the cookie", "In the URL", "On the server", "In the browser's local storage"]),
    Q("truefalse", "A cookie set with `setcookie()` is immediately available in `$_COOKIE` during the same request.", False,
      "`$_COOKIE` contains what the browser sent with the request; the new cookie appears on the next one."),
    Q("mcq", "Which call defeats session fixation at login?", 1,
      "A new id after authentication makes any id an attacker planted useless.",
      options=["session_destroy()", "session_regenerate_id(true)", "session_start()", "setcookie('PHPSESSID', '')"]),
    Q("multi", "Which cookie attributes help against XSS and CSRF damage?", [1, 2, 3],
      "`HttpOnly` hides the cookie from scripts, `Secure` limits it to HTTPS, and `SameSite` limits cross-site sending. `Path` only selects URLs.",
      options=["Path", "HttpOnly", "Secure", "SameSite"]),
    Q("fill", "A CSRF token should be generated with `bin2hex(___(32))`.", "random_bytes",
      "`random_bytes` returns cryptographically secure bytes."),
    Q("debug", "This check is vulnerable in a subtle way. What should replace `==`?", "`hash_equals($session['csrf'], $post['csrf'])`",
      "A plain comparison can leak timing information and, with loose comparison, accept unexpected values.",
      code="if ($_SESSION['csrf'] == $_POST['csrf']) { save(); }"),
    Q("short", "Why must a state-changing action never use GET?", "Links, images and prefetching can trigger GET requests without user intent, and tokens in URLs leak.",
      "GET must be safe and repeatable; use POST with a CSRF token."),
    Q("output", "What does this print?", "string(1) \"1\"",
      "Cookie values are always strings.",
      code="$_COOKIE = ['visits' => '1'];\nvar_dump($_COOKIE['visits']);"),
    Q("truefalse", "Storing the user's role in a cookie is safe if the page escapes it on output.", False,
      "Escaping protects output, not integrity: the user can edit the cookie. Keep roles on the server."),
])

assignment = L("Assignment: Session-Based Login System", 60, r"""
## Learning objectives

- Implement login, logout, idle timeout, CSRF protection and flash messages as testable functions.
- Show with a scripted request sequence that every defence works.

## Context

Most web applications start with a login system. In this assignment you build its core without a web server: each function receives the session and the request data as arrays, exactly as a real controller would receive `$_SESSION` and `$_POST`. A fake clock makes the idle timeout testable. Run the demonstration at the end and make sure each line proves one requirement.
""", assignment=A(
    "Session login system",
    r"""
Build the core of a login system as functions that operate on a session array.
""",
    [
        "`attempt_login(array &$session, array $users, array $post, int $now): string` verifies the CSRF token, then the credentials with `password_verify`, then stores `user` and `last_activity` and queues a success flash. Return a short status string.",
        "`require_login(array &$session, int $now): ?string` returns the user name or `null`; it enforces a 10-minute idle timeout.",
        "`logout(array &$session): void` clears the session data but keeps the ability to flash `Signed out.`.",
        "Generate the CSRF token with `random_bytes` and compare with `hash_equals`.",
        "Demonstrate: missing token, wrong password, correct login, access within the timeout, access after the timeout and logout.",
    ],
    [("Credential and token checks in the right order", 25), ("Idle timeout logic", 20), ("Flash messages", 15),
     ("Secure primitives (random_bytes, hash_equals, password_verify)", 25), ("Clean structure and demonstration", 15)],
    ["Keep all state in the `$session` array so the code runs on the command line.",
     "Check the CSRF token first: do not reveal whether the user exists to a forged request."],
    C("Session login reference solution", r"""
<?php
declare(strict_types=1);

const IDLE = 600;

function attempt_login(array &$session, array $users, array $post, int $now): string
{
    if (!isset($session['csrf'], $post['csrf']) || !hash_equals($session['csrf'], (string) $post['csrf'])) {
        return 'rejected: bad token';
    }
    $name = (string) ($post['name'] ?? '');
    $hash = $users[$name] ?? password_hash('dummy', PASSWORD_DEFAULT);   // keep the timing similar
    if (!password_verify((string) ($post['password'] ?? ''), $hash) || !isset($users[$name])) {
        return 'rejected: bad credentials';
    }
    $csrf = $session['csrf'];
    $session = ['csrf' => $csrf, 'user' => $name, 'last_activity' => $now, 'flash' => [['success', "Welcome, $name."]]];
    return 'logged in';
}

function require_login(array &$session, int $now): ?string
{
    if (!isset($session['user'])) { return null; }
    if ($now - $session['last_activity'] > IDLE) {
        $session = ['csrf' => $session['csrf'], 'flash' => [['warning', 'Session expired.']]];
        return null;
    }
    $session['last_activity'] = $now;
    return $session['user'];
}

function logout(array &$session): void
{
    $session = ['csrf' => $session['csrf'] ?? '', 'flash' => [['info', 'Signed out.']]];
}

$users = ['maya' => password_hash('correct horse', PASSWORD_DEFAULT)];
$session = ['csrf' => bin2hex(random_bytes(16))];
$token = $session['csrf'];

echo attempt_login($session, $users, ['name' => 'maya', 'password' => 'correct horse'], 0), "\n";
echo attempt_login($session, $users, ['name' => 'maya', 'password' => 'nope', 'csrf' => $token], 0), "\n";
echo attempt_login($session, $users, ['name' => 'maya', 'password' => 'correct horse', 'csrf' => $token], 100), "\n";
echo require_login($session, 400) ?? 'anonymous', "\n";
echo require_login($session, 1100) ?? 'anonymous', "\n";
echo json_encode($session['flash']), "\n";
attempt_login($session, $users, ['name' => 'maya', 'password' => 'correct horse', 'csrf' => $token], 1200);
logout($session);
echo json_encode($session['flash']), ' ', require_login($session, 1300) ?? 'anonymous', "\n";
""", r"""
rejected: bad token
rejected: bad credentials
logged in
maya
anonymous
[["warning","Session expired."]]
[["info","Signed out."]] anonymous
""", "The token is checked first, then the credentials. A user active at 100 and 400 is still valid at 400; at 1100 the 700 seconds of inactivity exceed the 10-minute limit, so the session is cleared and a warning flash is queued. After the final login and logout only the sign-out notice remains."),
))

MODULE = MOD("Sessions, Cookies, CSRF Protection and Flash Messages",
             "Keeping state on the stateless web: cookies and their security attributes, server-side sessions, login state, CSRF tokens and one-time flash messages.",
             [L1, L2, L3], practice, quiz, assignment,
             concepts_title="State on the web",
             concepts_desc="Cookies, sessions, CSRF protection and flash messages with runnable examples.")
