## Learning objectives

By the end of this lesson you will be able to:

- map domain exceptions to HTTP status codes in one place,
- apply session authentication, role checks and CSRF protection to state-changing routes,
- write a minimal test harness and test the service rules,
- review the project against a short checklist before you call it finished,
- prepare a README and run instructions that another developer can follow.

## The HTTP layer

The HTTP layer is a thin adapter. A controller reads the request (path, JSON body, session user), calls one service method and converts the result into a response. Exceptions from the service are converted in **one central place**: `NotFound` becomes 404, `Forbidden` 403, `InvalidTransition` 409, `InvalidArgumentException` 422, an unauthenticated request 401, and anything unexpected 500 with a generic message while the details are written to a log. Controllers never need `try/catch` for these cases, which keeps them short and consistent.

## Authentication and CSRF

Browser users sign in with an email and password and receive a session. After a successful login call `session_regenerate_id(true)` to prevent session fixation, store only the user id in the session and load the user from the database on each request, so a changed role or a deactivated account takes effect immediately. Cookies get `HttpOnly`, `Secure` and `SameSite=Lax` (or `Strict`). Every state-changing request (POST, PUT, PATCH, DELETE) coming from a browser session must carry a **CSRF token** that is compared with `hash_equals` against the token stored in the session; API clients using bearer tokens do not need it because browsers do not attach those automatically.

## Tests

A test harness can be very small: a function that runs a closure and reports pass or fail. Real projects use **PHPUnit**, but the idea is identical: arrange (build an in-memory database and users), act (call the service), assert (compare with the expected result or expected exception). Write tests for the rules you listed in the planning lesson: ownership, forbidden actions, allowed and refused transitions, validation limits. A rule without a test is a rule that will eventually break unnoticed.

## Final review checklist

Before you submit the capstone, check each point: all SQL uses prepared statements; all HTML output is escaped; passwords are hashed and never logged; sessions are regenerated at login and cookies are flagged; state-changing requests check CSRF; every route checks authentication and authorisation; errors never leak stack traces; configuration and secrets are outside the source code and outside the web root; there is a test for every rule.

## Documentation

A good README answers four questions: what is it, how do I install it (`composer install`, create the database, run migrations), how do I run it (`php -S localhost:8000 -t public`), and how do I run the tests. Add the API routes with example requests and the list of roles and their permissions. Clear documentation is part of professional work and is part of the grading of this capstone.

#### Example: A central exception-to-status mapper and a CSRF guard

```php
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
```

Expected output:

```text
no session          401 {"error":"Sign in first"}
read ok             200 {"tickets":2}
post without token  403 {"error":"Invalid CSRF token"}
post with token     200 {"changed":true}
not found           404 {"error":"Ticket 9 not found"}
bad transition      409 {"error":"open -> resolved is not allowed"}
bug                 500 {"error":"Internal server error"}
```

One function decides the status for every exception. The unexpected `LogicException` returns a generic message while its secret detail goes to the log only. The CSRF token is compared with `hash_equals`.

#### Example: A minimal test harness for the service rules

```php
<?php
declare(strict_types=1);

final class Counter
{
    public int $passed = 0;
    public int $failed = 0;
}

function test(Counter $c, string $name, callable $fn): void
{
    try {
        $fn();
        $c->passed++;
        echo "PASS $name\n";
    } catch (Throwable $e) {
        $c->failed++;
        echo "FAIL $name: ", $e->getMessage(), "\n";
    }
}

function assert_same(mixed $expected, mixed $actual): void
{
    if ($expected !== $actual) {
        throw new RuntimeException('expected ' . var_export($expected, true) . ', got ' . var_export($actual, true));
    }
}

function assert_throws(string $class, callable $fn): void
{
    try {
        $fn();
    } catch (Throwable $e) {
        if (!$e instanceof $class) {
            throw new RuntimeException("expected $class, got " . $e::class);
        }
        return;
    }
    throw new RuntimeException("expected $class, nothing thrown");
}

function can_transition(string $from, string $to): bool
{
    $flow = ['open' => ['in_progress', 'closed'], 'in_progress' => ['resolved', 'open'], 'resolved' => ['closed', 'in_progress'], 'closed' => []];
    if (!isset($flow[$from])) {
        throw new InvalidArgumentException("Unknown status $from");
    }
    return in_array($to, $flow[$from], true);
}

$c = new Counter();
test($c, 'open can start work', fn () => assert_same(true, can_transition('open', 'in_progress')));
test($c, 'open cannot jump to resolved', fn () => assert_same(false, can_transition('open', 'resolved')));
test($c, 'closed is final', fn () => assert_same(false, can_transition('closed', 'open')));
test($c, 'unknown status is rejected', fn () => assert_throws(InvalidArgumentException::class, fn () => can_transition('deleted', 'open')));
test($c, 'this test is wrong on purpose', fn () => assert_same(true, can_transition('closed', 'open')));
echo "passed: {$c->passed}, failed: {$c->failed}\n";
```

Expected output:

```text
PASS open can start work
PASS open cannot jump to resolved
PASS closed is final
PASS unknown status is rejected
FAIL this test is wrong on purpose: expected true, got false
passed: 4, failed: 1
```

A failing test is reported with expected and actual values instead of stopping the run. The last test is wrong on purpose so you can see what a failure looks like.

## Common mistakes

- Handling exceptions separately in every controller.
- Skipping CSRF checks for delete or status-change routes.
- Not regenerating the session id after login.
- Writing tests only for the happy path.
- Leaving `display_errors` on in a deployed application.
- Submitting a project without instructions to run it.
