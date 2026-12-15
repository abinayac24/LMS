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

#### Example: A migration runner with a schema history table

```php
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
```

Expected output:

```text
first run: 001_users, 002_tickets
second run: []
third run: 003_comments
CHECK constraint rejected the role
foreign key rejected a missing requester
```

Each migration runs once, inside a transaction, and is recorded. Running the runner again applies nothing; adding a new migration applies only that one. The database rejects an invalid role and a ticket without a real requester, regardless of application code.

#### Example: Modelling the ticket status workflow as an enum

```php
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
```

Expected output:

```text
Open        -> In progress, Closed
In progress -> Resolved, Open
Resolved    -> Closed, In progress
Closed      -> (final)
bool(false)
bool(true)
NULL
```

The enum documents the allowed workflow in one place. `tryFrom` converts untrusted text to a status or `null` without throwing, which is what request validation needs.

## Common mistakes

- Starting to code the HTTP layer before the data model and rules are clear.
- Enforcing a rule only in the form and not in the service or database.
- Editing migrations that other environments have already applied.
- Storing status values as free text without a CHECK constraint or enum.
- Building everything at once instead of one tested vertical slice.
