<?php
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
