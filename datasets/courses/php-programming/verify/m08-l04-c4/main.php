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
