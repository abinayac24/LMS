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

#### Example: Building a Set-Cookie header and reading the Cookie header

```php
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
```

Expected output:

```text
Set-Cookie: theme=dark%20mode; Max-Age=2592000; Path=/; Secure; HttpOnly; SameSite=Lax
Array
(
    [theme] => dark mode
    [lang] => en
    [empty] => 
)
```

This is what `setcookie()` sends and what PHP puts into `$_COOKIE`, written by hand so you can see the wire format. Spaces are percent-encoded. Because the command line has no browser, the real `setcookie()` call cannot be demonstrated with output here.

#### Example: A signed cookie value

```php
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
```

Expected output:

```text
lang=hi.e037fbbe14396ec66cff8177613ea6a02b8acccd1ed1ce329d89a0c348e2128f
string(7) "lang=hi"
NULL
NULL
```

The HMAC proves that the value was written by the server. Editing the value invalidates the signature, and `hash_equals` compares without leaking timing information. The secret must be long, random and kept out of the repository.

#### Example: Remember-me preferences with safe defaults

```php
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
```

Expected output:

```text
dark
light
light
```

Even a harmless cookie is validated against an allow list before use, because the user can set it to anything.

## Common mistakes

- Calling `setcookie()` after output has started ("headers already sent").
- Expecting the new cookie to appear in `$_COOKIE` in the same request.
- Storing roles, prices or personal data in a cookie.
- Forgetting `Secure`, `HttpOnly` and `SameSite` for cookies that matter.
- Using `unserialize()` on cookie data, which can run attacker-controlled code. Use JSON and validate it.
