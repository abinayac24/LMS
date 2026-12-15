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

#### Example: A complete session life cycle with an in-memory handler

```php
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
```

Expected output:

```text
stored: user_id|i:42;name|s:4:"Asha";
welcome back, Asha (user 42)
sessions left: 0
```

PHP serialises `$_SESSION` into one string and hands it to the handler's `write`. The second `session_start()` with the same id reads it back. `session_destroy()` calls `destroy`, leaving no stored data.

#### Example: Login, logout and idle timeout as functions

```php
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
```

Expected output:

```text
NULL
int(7)
NULL
array(0) {
}
```

The state is passed by reference so the functions can be tested with a plain array and a fake clock. Every valid request refreshes `last_activity`, so the 15 minutes count from the last use.

#### Example: Secure session cookie parameters

```php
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
```

Expected output:

```text
secure=true httponly=true samesite=Lax
use_only_cookies=1
```

These parameters must be set before `session_start()`. The cookie then carries `Secure`, `HttpOnly` and `SameSite=Lax`.

## Common mistakes

- Output before `session_start()`, which makes the cookie header fail.
- Not regenerating the session id when the privilege level changes (login, logout, role change).
- Keeping the session cookie for years or without `HttpOnly` and `Secure`.
- Storing large objects or passwords in `$_SESSION`.
- Forgetting that two parallel requests of the same session are serialised by the default file handler (lock); release it early with `session_write_close()` in long scripts.
