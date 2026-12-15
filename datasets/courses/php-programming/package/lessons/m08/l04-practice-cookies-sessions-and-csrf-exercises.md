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

#### Example: B1/B2 solution

```php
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
```

Expected output:

```text
dark light light
123
```

The session array persists between the three calls, exactly as `$_SESSION` does between requests.

#### Example: I1/I2 solution: login and cart

```php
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
```

Expected output:

```text
bool(false)
bool(true)
bool(false)
19.5
7.5 {"PEN":{"qty":5,"price":1.5}}
```

`password_verify` checks a password against a stored hash; unknown users and wrong passwords give the same `false`. The cart merges repeated SKUs: 3 + 2 pens at 1.50 plus one book at 12.00 is 19.50.

#### Example: A1 solution: login throttle

```php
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
```

Expected output:

```text
t=0 allowed
t=10 allowed
t=20 allowed
t=30 blocked
t=70 allowed
t=85 allowed
```

Three failures at 0, 10 and 20 seconds block the attempt at 30. At 70 the failure from second 0 has left the 60-second window, so a slot is free again; at 85 only the failure recorded at 70 still counts.

#### Example: Scenario solution: CSRF-protected add to cart

```php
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
```

Expected output:

```text
403 Invalid token
200 Added
422 Invalid item
422 Invalid item
{"PEN":2}
```

Only the second request passes the token check and the validation, so the cart holds 2 pens. The other three return an error status without touching the cart.
