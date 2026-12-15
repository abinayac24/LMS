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

#### Example: Generating and verifying a CSRF token

```php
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
```

Expected output:

```text
64 hex characters
field ok
bool(true)
bool(false)
bool(false)
bool(false)
```

`random_bytes(32)` gives 256 bits, written as 64 hex characters. The token value itself changes with every run, so the example prints only its length. Only the exact stored token passes; a forged, missing or session-less token fails.

#### Example: Flash messages that disappear after one read

```php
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
```

Expected output:

```text
[success] Profile saved.
[warning] Your password expires in 5 days.
after reading: 0 messages
```

`take_flashes` returns the queued messages and removes them in the same step, so a page refresh shows nothing. The messages are escaped when printed.

#### Example: A protected POST handler with Post/Redirect/Get

```php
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
```

Expected output:

```text
403 Forbidden: invalid CSRF token
redirect: /profile (form again)
redirect: /profile
[{"type":"error","message":"Name is required."},{"type":"success","message":"Saved Ravi."}]
```

The first call has no token and is rejected before any work is done. The next two pass the check; the second one fails validation and stores an error flash, the third stores a success flash. Every successful handling ends with a redirect.

## Common mistakes

- Generating tokens with `rand()`, `mt_rand()` or `uniqid()`.
- Comparing tokens with `==` instead of `hash_equals`.
- Protecting only some forms: every state-changing request needs a check.
- Letting GET requests change data.
- Showing flash messages unescaped.
