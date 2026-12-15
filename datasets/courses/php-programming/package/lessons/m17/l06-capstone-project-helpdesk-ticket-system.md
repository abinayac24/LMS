## Learning objectives

- Deliver a complete, secure, tested application that combines the whole course.
- Document the design and the decisions so another developer can take over.

## Context

This is the **capstone project** of the course. You will build the helpdesk ticket system you planned in this module: migrations, repositories, a service with business rules and transactions, an HTTP layer with central error handling, authentication with CSRF protection, tests and a short README. The reference solution below is deliberately compact (one file, in-memory SQLite) so you can compare structure and behaviour; your own project should use separate files under `src/` with Composer PSR-4 autoloading.

## Assignment: Helpdesk Ticket System

Build a helpdesk ticket system for a school IT office with requesters, agents and an administrator.

### Requirements

1. Migrations for `users`, `tickets`, `comments` and `ticket_history` with foreign keys, CHECK constraints and an index; a runner that applies each once.
2. Registration with `password_hash` (minimum 10 characters) and login with one generic failure message.
3. `TicketService` with `open`, `get`, `changeStatus` and `comment`: ownership rules, status workflow, validation, transactions and a history row per status change.
4. HTTP layer with central exception mapping (401, 403, 404, 409, 422, 500) and a CSRF check on every state-changing request.
5. At least eight automated assertions covering ownership, forbidden actions, workflow and validation.
6. A README (as text in your submission) with install, run and test commands, the API routes, roles and the security decisions you made.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Data model, migrations and constraints | 15 |
| Service rules, transactions and audit trail | 25 |
| Authentication, authorisation and CSRF | 20 |
| HTTP layer and error handling | 15 |
| Tests | 15 |
| README, structure and code quality | 10 |

### Hints

- Build one vertical slice first: open a ticket and read it back.
- Write the tests from your own rule list before writing the HTTP layer.
- Check the final checklist from the lesson: prepared statements, escaping, hashing, CSRF, authorisation, errors.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Helpdesk reference solution (compact)

```php
<?php
declare(strict_types=1);

final class NotFound extends RuntimeException {}
final class Forbidden extends RuntimeException {}
final class Conflict extends RuntimeException {}

final class Helpdesk
{
    private const FLOW = ['open' => ['in_progress', 'closed'], 'in_progress' => ['resolved', 'open'], 'resolved' => ['closed', 'in_progress'], 'closed' => []];

    public function __construct(private PDO $pdo) {}

    public static function migrate(PDO $pdo): void
    {
        $pdo->exec('PRAGMA foreign_keys = ON');
        $pdo->exec("
            CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL, password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('requester','agent','admin')));
            CREATE TABLE tickets (id INTEGER PRIMARY KEY, requester_id INTEGER NOT NULL REFERENCES users(id), assignee_id INTEGER REFERENCES users(id),
                title TEXT NOT NULL, description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','in_progress','resolved','closed')));
            CREATE INDEX idx_tickets_requester ON tickets(requester_id);
            CREATE TABLE comments (id INTEGER PRIMARY KEY, ticket_id INTEGER NOT NULL REFERENCES tickets(id), author_id INTEGER NOT NULL REFERENCES users(id), body TEXT NOT NULL);
            CREATE TABLE ticket_history (id INTEGER PRIMARY KEY, ticket_id INTEGER NOT NULL REFERENCES tickets(id), changed_by INTEGER NOT NULL, old_status TEXT, new_status TEXT NOT NULL);
        ");
    }

    public function register(string $email, string $name, string $password, string $role = 'requester'): int
    {
        if (!filter_var($email, FILTER_VALIDATE_EMAIL) || trim($name) === '' || strlen($password) < 10) {
            throw new InvalidArgumentException('Valid email, name and a password of 10+ characters are required');
        }
        try {
            $this->pdo->prepare('INSERT INTO users (email, name, password_hash, role) VALUES (?, ?, ?, ?)')
                ->execute([strtolower($email), trim($name), password_hash($password, PASSWORD_DEFAULT), $role]);
        } catch (PDOException) {
            throw new Conflict('Email already registered');
        }
        return (int) $this->pdo->lastInsertId();
    }

    public function login(string $email, string $password): ?array
    {
        $stmt = $this->pdo->prepare('SELECT id, role, password_hash FROM users WHERE email = ?');
        $stmt->execute([strtolower($email)]);
        $u = $stmt->fetch(PDO::FETCH_ASSOC);
        $ok = password_verify($password, $u['password_hash'] ?? password_hash('dummy', PASSWORD_DEFAULT));
        return $ok && $u ? ['id' => (int) $u['id'], 'role' => $u['role']] : null;
    }

    public function open(array $user, string $title, string $description): int
    {
        $title = trim($title);
        if ($title === '' || mb_strlen($title) > 120 || trim($description) === '') {
            throw new InvalidArgumentException('Title (max 120) and description are required');
        }
        return $this->tx(function () use ($user, $title, $description): int {
            $this->pdo->prepare('INSERT INTO tickets (requester_id, title, description) VALUES (?, ?, ?)')->execute([$user['id'], $title, trim($description)]);
            $id = (int) $this->pdo->lastInsertId();
            $this->log($id, $user['id'], null, 'open');
            return $id;
        });
    }

    public function get(array $user, int $id): array
    {
        $stmt = $this->pdo->prepare('SELECT * FROM tickets WHERE id = ?');
        $stmt->execute([$id]);
        $t = $stmt->fetch(PDO::FETCH_ASSOC);
        if ($t === false || ($user['role'] === 'requester' && (int) $t['requester_id'] !== $user['id'])) {
            throw new NotFound("Ticket $id not found");
        }
        return $t;
    }

    public function changeStatus(array $user, int $id, string $to): void
    {
        $t = $this->get($user, $id);
        if ($user['role'] === 'requester') {
            throw new Forbidden('Only agents can change the status');
        }
        if (!in_array($to, self::FLOW[$t['status']], true)) {
            throw new Conflict("{$t['status']} -> $to is not allowed");
        }
        $this->tx(function () use ($user, $id, $t, $to): void {
            $this->pdo->prepare('UPDATE tickets SET status = ?, assignee_id = COALESCE(assignee_id, ?) WHERE id = ?')->execute([$to, $user['id'], $id]);
            $this->log($id, $user['id'], $t['status'], $to);
        });
    }

    public function comment(array $user, int $id, string $body): void
    {
        $t = $this->get($user, $id);
        $body = trim($body);
        if ($body === '' || mb_strlen($body) > 2000) {
            throw new InvalidArgumentException('Comment must have 1-2000 characters');
        }
        if ($t['status'] === 'closed') {
            throw new Conflict('Closed tickets accept no comments');
        }
        $this->pdo->prepare('INSERT INTO comments (ticket_id, author_id, body) VALUES (?, ?, ?)')->execute([$id, $user['id'], $body]);
    }

    public function trail(int $id): string
    {
        $stmt = $this->pdo->prepare("SELECT group_concat(COALESCE(old_status, '-') || '>' || new_status, ' ') FROM (SELECT * FROM ticket_history WHERE ticket_id = ? ORDER BY id)");
        $stmt->execute([$id]);
        return (string) $stmt->fetchColumn();
    }

    private function log(int $ticket, int $by, ?string $from, string $to): void
    {
        $this->pdo->prepare('INSERT INTO ticket_history (ticket_id, changed_by, old_status, new_status) VALUES (?, ?, ?, ?)')->execute([$ticket, $by, $from, $to]);
    }

    private function tx(callable $fn): mixed
    {
        $this->pdo->beginTransaction();
        try {
            $result = $fn();
            $this->pdo->commit();
            return $result;
        } catch (Throwable $e) {
            $this->pdo->rollBack();
            throw $e;
        }
    }
}

function http(callable $action, ?array $user, string $method, ?string $csrf, string $token): array
{
    if ($user === null) { return [401, 'sign in']; }
    if ($method !== 'GET' && !hash_equals($token, (string) $csrf)) { return [403, 'bad csrf token']; }
    try {
        $r = $action($user);
        return [200, $r ?? 'ok'];
    } catch (NotFound $e) { return [404, $e->getMessage()]; }
    catch (Forbidden $e) { return [403, $e->getMessage()]; }
    catch (Conflict $e) { return [409, $e->getMessage()]; }
    catch (InvalidArgumentException $e) { return [422, $e->getMessage()]; }
}

$pdo = new PDO('sqlite::memory:', options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
Helpdesk::migrate($pdo);
$app = new Helpdesk($pdo);
$app->register('asha@school.test', 'Asha', 'asha-secret-pass');
$app->register('ravi@school.test', 'Ravi', 'ravi-secret-pass');
$app->register('meera@school.test', 'Meera', 'meera-secret-pass', 'agent');

$asha = $app->login('asha@school.test', 'asha-secret-pass');
$ravi = $app->login('ravi@school.test', 'ravi-secret-pass');
$meera = $app->login('meera@school.test', 'meera-secret-pass');
$csrf = bin2hex(random_bytes(8));

$passed = 0; $failed = 0;
$check = function (string $name, bool $cond) use (&$passed, &$failed): void {
    $cond ? $passed++ : $failed++;
    echo ($cond ? 'PASS ' : 'FAIL '), $name, "\n";
};

$id = $app->open($asha, 'Wi-Fi is down', 'Lab 2 has no connection');
$check('wrong password gives null', $app->login('asha@school.test', 'nope') === null);
$check('requester sees own ticket', $app->get($asha, $id)['title'] === 'Wi-Fi is down');
$check('other requester gets 404', http(fn ($u) => $app->get($u, $id), $ravi, 'GET', null, $csrf)[0] === 404);
$check('requester cannot change status (403)', http(fn ($u) => $app->changeStatus($u, $id, 'closed'), $asha, 'POST', $csrf, $csrf)[0] === 403);
$check('missing csrf token (403)', http(fn ($u) => $app->changeStatus($u, $id, 'in_progress'), $meera, 'POST', null, $csrf)[0] === 403);
$check('illegal transition (409)', http(fn ($u) => $app->changeStatus($u, $id, 'resolved'), $meera, 'POST', $csrf, $csrf)[0] === 409);
$check('agent starts work (200)', http(fn ($u) => $app->changeStatus($u, $id, 'in_progress'), $meera, 'POST', $csrf, $csrf)[0] === 200);
$check('invalid comment (422)', http(fn ($u) => $app->comment($u, $id, ''), $asha, 'POST', $csrf, $csrf)[0] === 422);
$check('anonymous request (401)', http(fn ($u) => [], null, 'GET', null, $csrf)[0] === 401);
$app->changeStatus($meera, $id, 'resolved');
$app->changeStatus($meera, $id, 'closed');
$check('closed ticket refuses comments (409)', http(fn ($u) => $app->comment($u, $id, 'thanks'), $asha, 'POST', $csrf, $csrf)[0] === 409);
$check('history recorded in order', $app->trail($id) === '->open open>in_progress in_progress>resolved resolved>closed');
echo 'trail: ', $app->trail($id), "\n";
echo "passed: $passed, failed: $failed\n";
```

Expected output:

```text
PASS wrong password gives null
PASS requester sees own ticket
PASS other requester gets 404
PASS requester cannot change status (403)
PASS missing csrf token (403)
PASS illegal transition (409)
PASS agent starts work (200)
PASS invalid comment (422)
PASS anonymous request (401)
PASS closed ticket refuses comments (409)
PASS history recorded in order
trail: ->open open>in_progress in_progress>resolved resolved>closed
passed: 11, failed: 0
```

A complete vertical slice in one file. Every rule is a service rule and is proved by a check on the HTTP status it produces. The history trail uses `-` as the previous status of the first row, so a ticket that went through the whole workflow shows four transitions.
