<?php
declare(strict_types=1);

final class NotFound extends RuntimeException {}
final class Forbidden extends RuntimeException {}
final class InvalidTransition extends RuntimeException {}

function status_for(Throwable $e): int
{
    return match (true) {
        $e instanceof NotFound => 404,
        $e instanceof Forbidden => 403,
        $e instanceof InvalidTransition => 409,
        $e instanceof InvalidArgumentException => 422,
        default => 500,
    };
}

function respond(callable $action, array $session, string $method, ?string $csrf): array
{
    if (!isset($session['user'])) {
        return [401, ['error' => 'Sign in first']];
    }
    if ($method !== 'GET' && !hash_equals($session['csrf'] ?? '', $csrf ?? '')) {
        return [403, ['error' => 'Invalid CSRF token']];
    }
    try {
        return [200, $action($session['user'])];
    } catch (Throwable $e) {
        $status = status_for($e);
        error_log($e::class . ': ' . $e->getMessage());     // details go to the log only
        return [$status, ['error' => $status === 500 ? 'Internal server error' : $e->getMessage()]];
    }
}

$session = ['user' => ['id' => 3, 'role' => 'agent'], 'csrf' => bin2hex(random_bytes(8))];
$tests = [
    ['no session', fn () => respond(fn () => [], [], 'GET', null)],
    ['read ok', fn () => respond(fn () => ['tickets' => 2], $session, 'GET', null)],
    ['post without token', fn () => respond(fn () => [], $session, 'POST', null)],
    ['post with token', fn () => respond(fn () => ['changed' => true], $session, 'POST', $session['csrf'])],
    ['not found', fn () => respond(fn () => throw new NotFound('Ticket 9 not found'), $session, 'GET', null)],
    ['bad transition', fn () => respond(fn () => throw new InvalidTransition('open -> resolved is not allowed'), $session, 'POST', $session['csrf'])],
    ['bug', fn () => respond(fn () => throw new LogicException('secret detail: /var/www/app.php'), $session, 'GET', null)],
];
ini_set('error_log', '/dev/null');
foreach ($tests as [$name, $run]) {
    [$status, $body] = $run();
    echo str_pad($name, 20), $status, ' ', json_encode($body), "\n";
}
