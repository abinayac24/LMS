## Learning objectives

By the end of this lesson you will be able to:

- implement repositories that use prepared statements only,
- put business rules and transactions into a service class,
- record an audit trail in the same transaction as the change,
- translate rule violations into domain exceptions,
- test a service against an in-memory database.

## Repositories

A repository hides SQL behind methods with domain names: `UserRepository::findByEmail()`, `TicketRepository::create()`, `TicketRepository::find()`, `TicketRepository::listForRequester()`. Each method uses a prepared statement with bound values, returns arrays or small value objects, and returns `null` when nothing is found. A repository does not decide whether the caller is allowed to see a row; that is the service's job. Keeping SQL in one place means a column rename touches one class and security reviews have one place to look for injection.

## Services

A service implements what the business wants. `TicketService::open()` validates the input, creates the ticket and writes a history row. `TicketService::changeStatus()` loads the ticket, checks that the acting user may change it, checks that the status transition is allowed, updates the ticket and writes a history row. These steps must succeed or fail together, so the service wraps them in a **transaction** (`beginTransaction`, `commit`, and `rollBack` in a `catch`). When a rule is violated the service throws a specific exception, for example `ForbiddenException`, `NotFoundException` or `InvalidTransition`; the HTTP layer later converts them into 403, 404 and 409 in one place.

## Authorisation belongs in the service

If only the controller checks permissions, any other entry point (a command-line script, a queue worker, another controller) bypasses them. Put the rule where the data is changed: a requester may read and comment on their own tickets, an agent may read all tickets and change statuses, an administrator may do everything. When a requester asks for somebody else's ticket, answer `404` rather than `403`, so the existence of the ticket is not revealed.

## Passwords

Passwords are hashed with `password_hash()` (bcrypt or Argon2) and checked with `password_verify()`. Never log or return the hash. When a login fails, use one generic message for both an unknown email and a wrong password, and call `password_verify` against a dummy hash for unknown emails so that the response time does not reveal which emails exist.

## Auditing in the same transaction

The `ticket_history` row is written in the same transaction as the status update. If the update fails, there is no history row; if the history cannot be written, the update is rolled back. This guarantees that the audit trail and the data never disagree.

## Testing the service

Because the service receives a `PDO` object, a test can create an in-memory SQLite database, run the migrations, insert a few users and call the service directly. You will see this in the example below, and you will extend it with assertions in the next lesson.

#### Example: Repositories and a ticket service with transactions

```php
<?php
declare(strict_types=1);

final class NotFound extends RuntimeException {}
final class Forbidden extends RuntimeException {}
final class InvalidTransition extends RuntimeException {}

final class TicketService
{
    private const FLOW = [
        'open' => ['in_progress', 'closed'],
        'in_progress' => ['resolved', 'open'],
        'resolved' => ['closed', 'in_progress'],
        'closed' => [],
    ];

    public function __construct(private PDO $pdo) {}

    public function open(array $user, string $title, string $description): int
    {
        $title = trim($title);
        if ($title === '' || mb_strlen($title) > 120 || trim($description) === '') {
            throw new InvalidArgumentException('Title (max 120) and description are required');
        }
        $this->pdo->beginTransaction();
        try {
            $this->pdo->prepare('INSERT INTO tickets (requester_id, title, description) VALUES (?, ?, ?)')
                ->execute([$user['id'], $title, trim($description)]);
            $id = (int) $this->pdo->lastInsertId();
            $this->history($id, $user['id'], null, 'open');
            $this->pdo->commit();
            return $id;
        } catch (Throwable $e) {
            $this->pdo->rollBack();
            throw $e;
        }
    }

    public function get(array $user, int $id): array
    {
        $stmt = $this->pdo->prepare('SELECT * FROM tickets WHERE id = ?');
        $stmt->execute([$id]);
        $ticket = $stmt->fetch(PDO::FETCH_ASSOC);
        if ($ticket === false || ($user['role'] === 'requester' && (int) $ticket['requester_id'] !== $user['id'])) {
            throw new NotFound("Ticket $id not found");
        }
        return $ticket;
    }

    public function changeStatus(array $user, int $id, string $to): void
    {
        if ($user['role'] === 'requester') {
            $this->get($user, $id);               // 404 for foreign tickets
            throw new Forbidden('Only agents can change the status');
        }
        $this->pdo->beginTransaction();
        try {
            $ticket = $this->get($user, $id);
            if (!in_array($to, self::FLOW[$ticket['status']], true)) {
                throw new InvalidTransition("{$ticket['status']} -> $to is not allowed");
            }
            $this->pdo->prepare("UPDATE tickets SET status = ?, assignee_id = COALESCE(assignee_id, ?) WHERE id = ?")->execute([$to, $user['id'], $id]);
            $this->history($id, $user['id'], $ticket['status'], $to);
            $this->pdo->commit();
        } catch (Throwable $e) {
            $this->pdo->rollBack();
            throw $e;
        }
    }

    public function history(int $ticketId, int $by, ?string $from, string $to): void
    {
        $this->pdo->prepare('INSERT INTO ticket_history (ticket_id, changed_by, old_status, new_status) VALUES (?, ?, ?, ?)')->execute([$ticketId, $by, $from, $to]);
    }

    public function trail(int $id): array
    {
        $stmt = $this->pdo->prepare('SELECT COALESCE(old_status, "-") || " -> " || new_status FROM ticket_history WHERE ticket_id = ? ORDER BY id');
        $stmt->execute([$id]);
        return $stmt->fetchAll(PDO::FETCH_COLUMN);
    }
}

$pdo = new PDO('sqlite::memory:', options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec('PRAGMA foreign_keys = ON');
$pdo->exec("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, role TEXT);
    CREATE TABLE tickets (id INTEGER PRIMARY KEY, requester_id INTEGER NOT NULL REFERENCES users(id), assignee_id INTEGER REFERENCES users(id), title TEXT NOT NULL, description TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open');
    CREATE TABLE ticket_history (id INTEGER PRIMARY KEY, ticket_id INTEGER NOT NULL REFERENCES tickets(id), changed_by INTEGER NOT NULL, old_status TEXT, new_status TEXT NOT NULL);
    INSERT INTO users VALUES (1, 'Asha', 'requester'), (2, 'Ravi', 'requester'), (3, 'Meera', 'agent');");

$svc = new TicketService($pdo);
$asha = ['id' => 1, 'role' => 'requester'];
$ravi = ['id' => 2, 'role' => 'requester'];
$meera = ['id' => 3, 'role' => 'agent'];

$id = $svc->open($asha, '  Wi-Fi is down in lab 2  ', 'Nobody can connect since 9 am.');
echo "opened ticket $id as: ", $svc->get($asha, $id)['title'], "\n";

$attempts = [
    'ravi reads asha ticket' => fn () => $svc->get($ravi, $id),
    'asha changes status' => fn () => $svc->changeStatus($asha, $id, 'closed'),
    'agent jumps to resolved' => fn () => $svc->changeStatus($meera, $id, 'resolved'),
    'agent starts work' => fn () => $svc->changeStatus($meera, $id, 'in_progress'),
    'agent resolves' => fn () => $svc->changeStatus($meera, $id, 'resolved'),
    'empty title' => fn () => $svc->open($asha, '', 'x'),
];
foreach ($attempts as $label => $fn) {
    try {
        $fn();
        echo str_pad($label, 25), "ok\n";
    } catch (Throwable $e) {
        echo str_pad($label, 25), get_class($e), ': ', $e->getMessage(), "\n";
    }
}
echo 'audit trail: ', implode(' | ', $svc->trail($id)), "\n";
echo 'assignee: ', $svc->get($meera, $id)['assignee_id'], "\n";
```

Expected output:

```text
opened ticket 1 as: Wi-Fi is down in lab 2
ravi reads asha ticket   NotFound: Ticket 1 not found
asha changes status      Forbidden: Only agents can change the status
agent jumps to resolved  InvalidTransition: open -> resolved is not allowed
agent starts work        ok
agent resolves           ok
empty title              InvalidArgumentException: Title (max 120) and description are required
audit trail: - -> open | open -> in_progress | in_progress -> resolved
assignee: 3
```

Rules are enforced in the service: another requester gets `NotFound` (not `Forbidden`), a requester cannot change status, and an illegal transition is refused. Failed attempts leave no history row, and the successful transitions produced one row each, in the same transaction as the update.

#### Example: Password hashing and a timing-safe login

```php
<?php
declare(strict_types=1);

final class Auth
{
    private string $dummyHash;

    /** @param array<string, array{id:int, hash:string}> $users */
    public function __construct(private array $users)
    {
        $this->dummyHash = password_hash('dummy-password', PASSWORD_DEFAULT);
    }

    public static function register(string $password): string
    {
        if (strlen($password) < 10) {
            throw new InvalidArgumentException('Password must have at least 10 characters');
        }
        return password_hash($password, PASSWORD_DEFAULT);
    }

    public function login(string $email, string $password): ?int
    {
        $user = $this->users[strtolower($email)] ?? null;
        $hash = $user['hash'] ?? $this->dummyHash;       // always verify something
        $ok = password_verify($password, $hash);
        return $ok && $user !== null ? $user['id'] : null;
    }
}

$hash = Auth::register('correct horse battery');
echo 'hash looks like a bcrypt/argon hash: ', str_starts_with($hash, '$') ? 'yes' : 'no', "\n";
echo 'hash is salted (two hashes differ): ', $hash !== Auth::register('correct horse battery') ? 'yes' : 'no', "\n";

$auth = new Auth(['asha@school.test' => ['id' => 7, 'hash' => $hash]]);
var_dump($auth->login('ASHA@school.test', 'correct horse battery'));
var_dump($auth->login('asha@school.test', 'wrong password'));
var_dump($auth->login('nobody@school.test', 'whatever'));
try {
    Auth::register('short');
} catch (InvalidArgumentException $e) {
    echo $e->getMessage(), "\n";
}
echo 'needs rehash: ', password_needs_rehash($hash, PASSWORD_DEFAULT) ? 'yes' : 'no', "\n";
```

Expected output:

```text
hash looks like a bcrypt/argon hash: yes
hash is salted (two hashes differ): yes
int(7)
NULL
NULL
Password must have at least 10 characters
needs rehash: no
```

Both failure cases return `null`, so the caller can show one message. Verifying a dummy hash for unknown emails keeps the work (and therefore the response time) similar, and each hash has its own random salt.

## Common mistakes

- Doing permission checks only in controllers.
- Updating a ticket and writing the history without a transaction.
- Returning 403 for resources the user should not know exist.
- Different login messages for "unknown user" and "wrong password".
- Concatenating user input into SQL instead of binding parameters.
- Swallowing exceptions in the service so callers cannot react to them.
