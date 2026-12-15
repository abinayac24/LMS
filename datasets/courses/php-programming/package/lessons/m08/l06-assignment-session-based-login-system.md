## Learning objectives

- Implement login, logout, idle timeout, CSRF protection and flash messages as testable functions.
- Show with a scripted request sequence that every defence works.

## Context

Most web applications start with a login system. In this assignment you build its core without a web server: each function receives the session and the request data as arrays, exactly as a real controller would receive `$_SESSION` and `$_POST`. A fake clock makes the idle timeout testable. Run the demonstration at the end and make sure each line proves one requirement.

## Assignment: Session login system

Build the core of a login system as functions that operate on a session array.

### Requirements

1. `attempt_login(array &$session, array $users, array $post, int $now): string` verifies the CSRF token, then the credentials with `password_verify`, then stores `user` and `last_activity` and queues a success flash. Return a short status string.
2. `require_login(array &$session, int $now): ?string` returns the user name or `null`; it enforces a 10-minute idle timeout.
3. `logout(array &$session): void` clears the session data but keeps the ability to flash `Signed out.`.
4. Generate the CSRF token with `random_bytes` and compare with `hash_equals`.
5. Demonstrate: missing token, wrong password, correct login, access within the timeout, access after the timeout and logout.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Credential and token checks in the right order | 25 |
| Idle timeout logic | 20 |
| Flash messages | 15 |
| Secure primitives (random_bytes, hash_equals, password_verify) | 25 |
| Clean structure and demonstration | 15 |

### Hints

- Keep all state in the `$session` array so the code runs on the command line.
- Check the CSRF token first: do not reveal whether the user exists to a forged request.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Session login reference solution

```php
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
```

Expected output:

```text
rejected: bad token
rejected: bad credentials
logged in
maya
anonymous
[["warning","Session expired."]]
[["info","Signed out."]] anonymous
```

The token is checked first, then the credentials. A user active at 100 and 400 is still valid at 400; at 1100 the 700 seconds of inactivity exceed the 10-minute limit, so the session is cleared and a warning flash is queued. After the final login and logout only the sign-out notice remains.
