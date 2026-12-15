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
