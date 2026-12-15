"""PHP-101 Module 17: Real-world capstone project (helpdesk ticket system)."""

from h import A, C, L, MOD, Q, links

L1 = L("Capstone Planning: Requirements, Data Model and Architecture", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- turn a short brief into requirements and user stories,
- design a relational data model with keys, constraints and indexes,
- choose an architecture that separates HTTP, services and data access,
- write a repeatable database migration runner,
- plan the work in small steps that you can test one at a time.

## The project: a helpdesk ticket system

In this capstone you build the core of a **helpdesk ticket system** for a school IT office. Students and staff report problems, agents work on them, and an administrator can see everything. It is small enough to finish and large enough to need everything from this course: classes and interfaces, exceptions, PDO with transactions, sessions and passwords, validation and escaping, a JSON API with correct status codes, an MVC-style structure and a security review.

## From brief to requirements

Start by writing down who uses the system and what each person must be able to do, as short **user stories**: "As a requester I can open a ticket with a title and description so that the office knows about my problem." "As an agent I can change the status of a ticket and add a comment." "As an administrator I can see all tickets and users." Then add the rules that are easy to forget: a ticket has exactly one requester; a closed ticket cannot be modified; status changes follow an allowed path (open, in progress, resolved, closed); requesters see only their own tickets; every status change is recorded in a history.

Writing the rules first has a practical benefit: each rule becomes a validation, a database constraint or a test, and you can check the finished program against the list.

## Data model

The relational model has four tables: `users` (id, email unique, name, password hash, role), `tickets` (id, requester id, assignee id nullable, title, description, status, priority, created and updated timestamps), `comments` (id, ticket id, author id, body, created timestamp) and `ticket_history` (id, ticket id, changed-by id, old status, new status, changed timestamp). Use **foreign keys** so a comment cannot refer to a missing ticket, **CHECK constraints** for the status and role values, and an **index** on the columns you filter by (`tickets.requester_id`, `tickets.status`). Constraints in the database are the last line of defence: they protect the data even if application code has a bug.

## Architecture

Keep three layers, each in its own namespace: `Http` (request, response, router, controllers) translates between HTTP and the application; `Service` (for example `TicketService`) holds business rules and transactions; `Repository` classes execute SQL with prepared statements. Controllers never contain SQL; repositories never know about HTTP. Dependencies are passed through constructors, so the services can be tested with an in-memory SQLite database. Configuration comes from the environment, never from source code.

## Migrations

A **migration** is a numbered, one-way change of the database schema. A small runner records which migrations were applied in a `schema_migrations` table and applies only the missing ones, so every developer and the server reach the same schema by running the same command. Never edit a migration that has been applied elsewhere; add a new one.

## Working in small steps

Build in this order and test after every step: (1) migrations and seed data, (2) repositories, (3) services with their rules, (4) the HTTP layer, (5) authentication and authorisation, (6) the security review. A working vertical slice early (create and read a ticket) is worth more than half-finished layers.
""", code=[
    C("A migration runner with a schema history table", r"""
<?php
declare(strict_types=1);

final class Migrator
{
    public function __construct(private PDO $pdo, private array $migrations) {}

    /** @return list<string> names applied in this run */
    public function run(): array
    {
        $this->pdo->exec('CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY, applied_at TEXT NOT NULL)');
        $done = $this->pdo->query('SELECT name FROM schema_migrations')->fetchAll(PDO::FETCH_COLUMN);
        $applied = [];
        foreach ($this->migrations as $name => $sql) {
            if (in_array($name, $done, true)) {
                continue;
            }
            $this->pdo->beginTransaction();
            try {
                $this->pdo->exec($sql);
                $this->pdo->prepare('INSERT INTO schema_migrations (name, applied_at) VALUES (?, ?)')->execute([$name, '2026-01-01T00:00:00Z']);
                $this->pdo->commit();
                $applied[] = $name;
            } catch (Throwable $e) {
                $this->pdo->rollBack();
                throw new RuntimeException("Migration $name failed: " . $e->getMessage(), 0, $e);
            }
        }
        return $applied;
    }
}

$migrations = [
    '001_users' => "CREATE TABLE users (
        id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
        password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK (role IN ('requester','agent','admin')))",
    '002_tickets' => "CREATE TABLE tickets (
        id INTEGER PRIMARY KEY, requester_id INTEGER NOT NULL REFERENCES users(id),
        assignee_id INTEGER REFERENCES users(id), title TEXT NOT NULL, description TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','in_progress','resolved','closed')),
        priority TEXT NOT NULL DEFAULT 'normal' CHECK (priority IN ('low','normal','high')));
        CREATE INDEX idx_tickets_status ON tickets(status);",
];

$pdo = new PDO('sqlite::memory:', options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec('PRAGMA foreign_keys = ON');
$m = new Migrator($pdo, $migrations);
echo 'first run: ', implode(', ', $m->run()), "\n";
echo 'second run: ', json_encode($m->run()), "\n";

$migrations['003_comments'] = 'CREATE TABLE comments (id INTEGER PRIMARY KEY, ticket_id INTEGER NOT NULL REFERENCES tickets(id), body TEXT NOT NULL)';
echo 'third run: ', implode(', ', (new Migrator($pdo, $migrations))->run()), "\n";

try {
    $pdo->exec("INSERT INTO users (email, name, password_hash, role) VALUES ('a@x.test', 'A', 'h', 'wizard')");
} catch (PDOException) {
    echo "CHECK constraint rejected the role\n";
}
try {
    $pdo->exec("INSERT INTO tickets (requester_id, title, description) VALUES (99, 'T', 'D')");
} catch (PDOException) {
    echo "foreign key rejected a missing requester\n";
}
""", r"""
first run: 001_users, 002_tickets
second run: []
third run: 003_comments
CHECK constraint rejected the role
foreign key rejected a missing requester
""", "Each migration runs once, inside a transaction, and is recorded. Running the runner again applies nothing; adding a new migration applies only that one. The database rejects an invalid role and a ticket without a real requester, regardless of application code."),
    C("Modelling the ticket status workflow as an enum", r"""
<?php
declare(strict_types=1);

enum Status: string
{
    case Open = 'open';
    case InProgress = 'in_progress';
    case Resolved = 'resolved';
    case Closed = 'closed';

    /** @return list<Status> */
    public function next(): array
    {
        return match ($this) {
            self::Open => [self::InProgress, self::Closed],
            self::InProgress => [self::Resolved, self::Open],
            self::Resolved => [self::Closed, self::InProgress],
            self::Closed => [],
        };
    }

    public function canMoveTo(self $to): bool
    {
        return in_array($to, $this->next(), true);
    }

    public function label(): string
    {
        return ucfirst(str_replace('_', ' ', $this->value));
    }
}

foreach (Status::cases() as $s) {
    echo str_pad($s->label(), 12), '-> ', $s->next() === [] ? '(final)' : implode(', ', array_map(fn (Status $n) => $n->label(), $s->next())), "\n";
}
var_dump(Status::Open->canMoveTo(Status::Resolved));
var_dump(Status::tryFrom('in_progress')?->canMoveTo(Status::Resolved));
var_dump(Status::tryFrom('deleted'));
""", r"""
Open        -> In progress, Closed
In progress -> Resolved, Open
Resolved    -> Closed, In progress
Closed      -> (final)
bool(false)
bool(true)
NULL
""", "The enum documents the allowed workflow in one place. `tryFrom` converts untrusted text to a status or `null` without throwing, which is what request validation needs."),
], after=r"""
## Common mistakes

- Starting to code the HTTP layer before the data model and rules are clear.
- Enforcing a rule only in the form and not in the service or database.
- Editing migrations that other environments have already applied.
- Storing status values as free text without a CHECK constraint or enum.
- Building everything at once instead of one tested vertical slice.
""", links=links("pdo", "enums", "pdo_tx", "traversy_pdo"))

L2 = L("Capstone Core: Repositories, Services and Transactions", 50, r"""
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
""", code=[
    C("Repositories and a ticket service with transactions", r"""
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
""", r"""
opened ticket 1 as: Wi-Fi is down in lab 2
ravi reads asha ticket   NotFound: Ticket 1 not found
asha changes status      Forbidden: Only agents can change the status
agent jumps to resolved  InvalidTransition: open -> resolved is not allowed
agent starts work        ok
agent resolves           ok
empty title              InvalidArgumentException: Title (max 120) and description are required
audit trail: - -> open | open -> in_progress | in_progress -> resolved
assignee: 3
""", "Rules are enforced in the service: another requester gets `NotFound` (not `Forbidden`), a requester cannot change status, and an illegal transition is refused. Failed attempts leave no history row, and the successful transitions produced one row each, in the same transaction as the update."),
    C("Password hashing and a timing-safe login", r"""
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
""", r"""
hash looks like a bcrypt/argon hash: yes
hash is salted (two hashes differ): yes
int(7)
NULL
NULL
Password must have at least 10 characters
needs rehash: no
""", "Both failure cases return `null`, so the caller can show one message. Verifying a dummy hash for unknown emails keeps the work (and therefore the response time) similar, and each hash has its own random salt."),
], after=r"""
## Common mistakes

- Doing permission checks only in controllers.
- Updating a ticket and writing the history without a transaction.
- Returning 403 for resources the user should not know exist.
- Different login messages for "unknown user" and "wrong password".
- Concatenating user input into SQL instead of binding parameters.
- Swallowing exceptions in the service so callers cannot react to them.
""", links=links("pdo_tx", "password_hash", "pdo_prepared", "exceptions"))

L3 = L("Capstone Delivery: HTTP Layer, Authorisation, Security and Tests", 50, r"""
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
""", code=[
    C("A central exception-to-status mapper and a CSRF guard", r"""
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
""", r"""
no session          401 {"error":"Sign in first"}
read ok             200 {"tickets":2}
post without token  403 {"error":"Invalid CSRF token"}
post with token     200 {"changed":true}
not found           404 {"error":"Ticket 9 not found"}
bad transition      409 {"error":"open -> resolved is not allowed"}
bug                 500 {"error":"Internal server error"}
""", "One function decides the status for every exception. The unexpected `LogicException` returns a generic message while its secret detail goes to the log only. The CSRF token is compared with `hash_equals`."),
    C("A minimal test harness for the service rules", r"""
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
""", r"""
PASS open can start work
PASS open cannot jump to resolved
PASS closed is final
PASS unknown status is rejected
FAIL this test is wrong on purpose: expected true, got false
passed: 4, failed: 1
""", "A failing test is reported with expected and actual values instead of stopping the run. The last test is wrong on purpose so you can see what a failure looks like."),
], after=r"""
## Common mistakes

- Handling exceptions separately in every controller.
- Skipping CSRF checks for delete or status-change routes.
- Not regenerating the session id after login.
- Writing tests only for the happy path.
- Leaving `display_errors` on in a deployed application.
- Submitting a project without instructions to run it.
""", links=links("session_regen", "owasp_csrf", "phpunit", "traversy_restapi"))

practice = L("Practice: Extending the Capstone", 60, r"""
## Learning objectives

- Extend an existing design with new features without breaking its rules.
- Practise writing queries, services and tests for realistic requirements.

## Beginner

**B1.** Write the SQL for a `comments` table (id, ticket id, author id, body, created timestamp) with foreign keys and a NOT NULL body, and an index on `ticket_id`.

**B2.** Write a function that returns a short ticket reference such as `HD-000042` from the id.

## Intermediate

**I1.** Add `TicketService::comment(array $user, int $ticketId, string $body)`: a requester may comment only on their own tickets, a closed ticket accepts no comments (409), and the body is between 1 and 2000 characters.

**I2.** Add a search method that finds tickets whose title contains a term (escape `%` and `_`) with status filter and pagination, using prepared statements.

## Advanced

**A1.** Implement optimistic locking: add a `version` column to `tickets`, include it in updates (`WHERE id = ? AND version = ?`) and raise a conflict if no row was updated.

## Debugging exercise

```php
$sql = "SELECT * FROM tickets WHERE title LIKE '%" . $_GET['q'] . "%'";
$rows = $pdo->query($sql)->fetchAll();
```

**What is wrong?** The search term is concatenated into the SQL, which allows SQL injection. Use a prepared statement with a bound parameter (`LIKE :term` with the value `'%' . $escaped . '%'`) and escape `%` and `_` if you want a literal match.

## Real-world scenario: SLA report

The office wants to know how many tickets were open longer than two days. Describe the query, which index would help, and how you would expose it to administrators only.
""", code=[
    C("B2 and I1 solution", r"""
<?php
declare(strict_types=1);

final class Conflict extends RuntimeException {}

function reference(int $id): string
{
    return sprintf('HD-%06d', $id);
}

function add_comment(PDO $pdo, array $user, int $ticketId, string $body): int
{
    $body = trim($body);
    $len = mb_strlen($body);
    if ($len < 1 || $len > 2000) {
        throw new InvalidArgumentException('Comment must have 1-2000 characters');
    }
    $stmt = $pdo->prepare('SELECT requester_id, status FROM tickets WHERE id = ?');
    $stmt->execute([$ticketId]);
    $t = $stmt->fetch(PDO::FETCH_ASSOC);
    if ($t === false || ($user['role'] === 'requester' && (int) $t['requester_id'] !== $user['id'])) {
        throw new OutOfBoundsException('Ticket not found');
    }
    if ($t['status'] === 'closed') {
        throw new Conflict('Closed tickets accept no comments');
    }
    $pdo->prepare('INSERT INTO comments (ticket_id, author_id, body) VALUES (?, ?, ?)')->execute([$ticketId, $user['id'], $body]);
    return (int) $pdo->lastInsertId();
}

$pdo = new PDO('sqlite::memory:', options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec("CREATE TABLE tickets (id INTEGER PRIMARY KEY, requester_id INTEGER, status TEXT);
    CREATE TABLE comments (id INTEGER PRIMARY KEY, ticket_id INTEGER NOT NULL REFERENCES tickets(id), author_id INTEGER NOT NULL, body TEXT NOT NULL);
    CREATE INDEX idx_comments_ticket ON comments(ticket_id);
    INSERT INTO tickets VALUES (1, 10, 'open'), (2, 10, 'closed');");

echo reference(42), ' ', reference(123456), "\n";
foreach ([
    [['id' => 10, 'role' => 'requester'], 1, 'Still broken'],
    [['id' => 11, 'role' => 'requester'], 1, 'Not mine'],
    [['id' => 10, 'role' => 'requester'], 2, 'Too late'],
    [['id' => 10, 'role' => 'requester'], 1, '   '],
    [['id' => 20, 'role' => 'agent'], 1, 'Looking into it'],
] as [$u, $tid, $body]) {
    try {
        echo 'comment id ' . add_comment($pdo, $u, $tid, $body) . "\n";
    } catch (Throwable $e) {
        echo get_class($e), ': ', $e->getMessage(), "\n";
    }
}
""", r"""
HD-000042 HD-123456
comment id 1
OutOfBoundsException: Ticket not found
Conflict: Closed tickets accept no comments
InvalidArgumentException: Comment must have 1-2000 characters
comment id 2
""", "The checks follow the same order as in the service: validate the input, find the ticket and its owner (a foreign ticket looks like a missing one), check the status, then write."),
    C("I2 solution: escaped LIKE search with pagination", r"""
<?php
declare(strict_types=1);

function search_tickets(PDO $pdo, string $term, ?string $status, int $page, int $perPage = 2): array
{
    $escaped = addcslashes($term, '%_\\');
    $sql = "SELECT id, title, status FROM tickets WHERE title LIKE :term ESCAPE '\\'";
    $params = [':term' => "%$escaped%"];
    if ($status !== null) {
        $sql .= ' AND status = :status';
        $params[':status'] = $status;
    }
    $sql .= ' ORDER BY id LIMIT :limit OFFSET :offset';
    $stmt = $pdo->prepare($sql);
    foreach ($params as $k => $v) {
        $stmt->bindValue($k, $v);
    }
    $stmt->bindValue(':limit', $perPage, PDO::PARAM_INT);
    $stmt->bindValue(':offset', max(0, ($page - 1) * $perPage), PDO::PARAM_INT);
    $stmt->execute();
    return $stmt->fetchAll(PDO::FETCH_ASSOC);
}

$pdo = new PDO('sqlite::memory:', options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec("CREATE TABLE tickets (id INTEGER PRIMARY KEY, title TEXT, status TEXT);
    INSERT INTO tickets (title, status) VALUES ('Wi-Fi down', 'open'), ('Wi-Fi slow', 'closed'), ('Printer jam', 'open'), ('100% CPU on lab PC', 'open'), ('Wifi login', 'open');");

echo json_encode(search_tickets($pdo, 'wi-fi', null, 1)), "\n";
echo json_encode(search_tickets($pdo, 'wi', 'open', 1)), "\n";
echo json_encode(search_tickets($pdo, 'wi', 'open', 2)), "\n";
echo json_encode(search_tickets($pdo, '%', null, 1)), "\n";
echo json_encode(search_tickets($pdo, "x' OR '1'='1", null, 1)), "\n";
""", r"""
[{"id":1,"title":"Wi-Fi down","status":"open"},{"id":2,"title":"Wi-Fi slow","status":"closed"}]
[{"id":1,"title":"Wi-Fi down","status":"open"},{"id":5,"title":"Wifi login","status":"open"}]
[]
[{"id":4,"title":"100% CPU on lab PC","status":"open"}]
[]
""", "Searching for `%` finds only the title that really contains a percent sign, because the wildcard is escaped. The injection attempt is treated as text and finds nothing."),
    C("A1 solution: optimistic locking with a version column", r"""
<?php
declare(strict_types=1);

final class StaleVersion extends RuntimeException {}

function update_title(PDO $pdo, int $id, string $title, int $expectedVersion): int
{
    $stmt = $pdo->prepare('UPDATE tickets SET title = ?, version = version + 1 WHERE id = ? AND version = ?');
    $stmt->execute([$title, $id, $expectedVersion]);
    if ($stmt->rowCount() !== 1) {
        throw new StaleVersion('The ticket was changed by someone else; reload and try again');
    }
    return $expectedVersion + 1;
}

$pdo = new PDO('sqlite::memory:', options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec("CREATE TABLE tickets (id INTEGER PRIMARY KEY, title TEXT, version INTEGER NOT NULL DEFAULT 1);
    INSERT INTO tickets (title) VALUES ('Original');");

$versionSeenByA = 1;
$versionSeenByB = 1;
echo 'A saves, new version ', update_title($pdo, 1, 'Edited by A', $versionSeenByA), "\n";
try {
    update_title($pdo, 1, 'Edited by B', $versionSeenByB);
} catch (StaleVersion $e) {
    echo 'B: ', $e->getMessage(), "\n";
}
echo 'stored: ', $pdo->query('SELECT title || " v" || version FROM tickets')->fetchColumn(), "\n";
""", r"""
A saves, new version 2
B: The ticket was changed by someone else; reload and try again
stored: Edited by A v2
""", "Both editors loaded version 1. The first update succeeds and bumps the version, so the second finds no matching row and is rejected instead of silently overwriting the first edit."),
])

quiz = L("Quiz: Planning and Building a Real Project", 20, r"""
## Learning objectives

- Check that you understand the architecture, rules and security decisions in the capstone.
- Justify each decision, not only name it.
""", quiz=[
    Q("mcq", "Where should the rule 'a requester may only see their own tickets' be enforced?", 2,
      "In the service layer, so every entry point (HTTP, CLI, workers) obeys it; the controller may add checks but cannot be the only place.",
      options=["Only in the template", "Only in the controller", "In the service that reads the data", "Only in JavaScript"]),
    Q("truefalse", "A foreign key or CHECK constraint is unnecessary when the application code validates the same rule.", False,
      "Database constraints protect the data even when application code has a bug or another program writes to the database."),
    Q("mcq", "Why are the status update and the history row written in one transaction?", 0,
      "Both succeed or both fail, so the audit trail never disagrees with the data.",
      options=["So both succeed or both fail", "To make the query faster", "Because SQLite requires it", "To avoid prepared statements"]),
    Q("fill", "A requester asks for a ticket that belongs to someone else. The API should answer with status ___ so the ticket's existence is not revealed.", "404",
      "403 would confirm that the ticket exists."),
    Q("short", "Why call `password_verify` against a dummy hash when the email is unknown?", "So the response time is similar for unknown and known emails and does not reveal which accounts exist.",
      "Timing differences can be used to enumerate users."),
    Q("multi", "Which of these belong in the HTTP layer?", [0, 2],
      "Reading the request and converting exceptions to status codes; SQL belongs to repositories and business rules to services.",
      options=["Mapping exceptions to status codes", "SQL queries", "CSRF token check", "Status workflow rules"]),
    Q("truefalse", "Editing an already applied migration is the right way to change a column in production.", False,
      "Add a new migration; applied migrations are history that other environments rely on."),
    Q("debug", "A search endpoint builds `LIKE '%$q%'` by string concatenation. What is the problem and the fix?", "SQL injection; bind the value with a prepared statement and escape LIKE wildcards.",
      "Use `LIKE :term ESCAPE '\\'` and bind `%escaped%` as a parameter."),
])

assignment = L("Capstone Project: Helpdesk Ticket System", 120, r"""
## Learning objectives

- Deliver a complete, secure, tested application that combines the whole course.
- Document the design and the decisions so another developer can take over.

## Context

This is the **capstone project** of the course. You will build the helpdesk ticket system you planned in this module: migrations, repositories, a service with business rules and transactions, an HTTP layer with central error handling, authentication with CSRF protection, tests and a short README. The reference solution below is deliberately compact (one file, in-memory SQLite) so you can compare structure and behaviour; your own project should use separate files under `src/` with Composer PSR-4 autoloading.
""", assignment=A(
    "Helpdesk Ticket System",
    r"""
Build a helpdesk ticket system for a school IT office with requesters, agents and an administrator.
""",
    [
        "Migrations for `users`, `tickets`, `comments` and `ticket_history` with foreign keys, CHECK constraints and an index; a runner that applies each once.",
        "Registration with `password_hash` (minimum 10 characters) and login with one generic failure message.",
        "`TicketService` with `open`, `get`, `changeStatus` and `comment`: ownership rules, status workflow, validation, transactions and a history row per status change.",
        "HTTP layer with central exception mapping (401, 403, 404, 409, 422, 500) and a CSRF check on every state-changing request.",
        "At least eight automated assertions covering ownership, forbidden actions, workflow and validation.",
        "A README (as text in your submission) with install, run and test commands, the API routes, roles and the security decisions you made.",
    ],
    [("Data model, migrations and constraints", 15), ("Service rules, transactions and audit trail", 25), ("Authentication, authorisation and CSRF", 20), ("HTTP layer and error handling", 15), ("Tests", 15), ("README, structure and code quality", 10)],
    ["Build one vertical slice first: open a ticket and read it back.", "Write the tests from your own rule list before writing the HTTP layer.", "Check the final checklist from the lesson: prepared statements, escaping, hashing, CSRF, authorisation, errors."],
    C("Helpdesk reference solution (compact)", r"""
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
""", r"""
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
""", "A complete vertical slice in one file. Every rule is a service rule and is proved by a check on the HTTP status it produces. The history trail uses `-` as the previous status of the first row, so a ticket that went through the whole workflow shows four transitions."),
))

MODULE = MOD("Real-World Capstone Project",
             "Plan, design and build a helpdesk ticket system: requirements and data model, migrations, repositories and services with transactions, HTTP layer, authentication, CSRF protection and tests.",
             [L1, L2, L3], practice, quiz, assignment,
             concepts_title="Capstone design and implementation",
             concepts_desc="Requirements, data model, services, HTTP layer, security and tests for a complete application.")
