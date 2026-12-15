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
