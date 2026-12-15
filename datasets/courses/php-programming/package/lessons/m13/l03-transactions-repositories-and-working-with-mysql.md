## Learning objectives

By the end of this lesson you will be able to:

- explain atomicity and use `beginTransaction`, `commit` and `rollBack`,
- write a repository class that hides SQL behind meaningful methods,
- model one-to-many data with foreign keys and joins,
- recognise the differences you must handle when moving from SQLite to MySQL.

## Transactions

Many operations consist of several statements that only make sense together: moving money means subtracting from one account **and** adding to another. A **transaction** groups statements so that either all of them take effect (`commit`) or none of them do (`rollBack`). This is the **atomicity** of ACID. Without a transaction a crash between the two statements loses money.

```php
$pdo->beginTransaction();
try {
    // several statements
    $pdo->commit();
} catch (Throwable $e) {
    $pdo->rollBack();
    throw $e;
}
```

Rules of thumb: keep transactions **short**, because they hold locks; do not wait for user input or call slow external services inside one; roll back on every exception and rethrow it; and remember that MySQL needs the InnoDB engine for transactions (MyISAM ignores them). Use `$pdo->inTransaction()` to check the state. Related ideas: **consistency** (constraints such as foreign keys and `CHECK` stay true), **isolation** (concurrent transactions do not see each other's half-done work) and **durability** (committed data survives a crash).

## Foreign keys and joins

A foreign key makes the database enforce that an order line refers to an existing order. SQLite needs `PRAGMA foreign_keys = ON` for each connection; MySQL InnoDB enforces them by default. Joins combine tables in one query: `SELECT o.id, c.name FROM orders o JOIN customers c ON c.id = o.customer_id`. Fetching all orders and then querying the customer inside a loop is the **N+1 query problem**; one join (or one `IN` query) is far faster.

## The repository pattern

Scattering SQL across controllers makes code hard to test and change. A **repository** is a class with methods named after what the application needs (`findByEmail`, `add`, `topCustomers`) that contains all SQL for one aggregate. The rest of the code receives plain arrays or objects. Combined with an interface you can replace it with an in-memory version in tests.

## From SQLite to MySQL

| Topic | SQLite (course examples) | MySQL / MariaDB |
|---|---|---|
| DSN | `sqlite::memory:` or a file | `mysql:host=...;dbname=...;charset=utf8mb4` |
| Auto id | `INTEGER PRIMARY KEY AUTOINCREMENT` | `INT AUTO_INCREMENT PRIMARY KEY` |
| Types | loosely typed | strict column types (`DECIMAL(10,2)` for money) |
| Engine | not applicable | InnoDB for transactions and foreign keys |
| Upsert | `INSERT ... ON CONFLICT` | `INSERT ... ON DUPLICATE KEY UPDATE` |

The PDO calls stay the same, so well-structured code only needs its SQL dialect adjusted.

#### Example: A money transfer with commit and rollback

```php
<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('CREATE TABLE accounts (id INTEGER PRIMARY KEY, owner TEXT, balance INTEGER NOT NULL CHECK (balance >= 0))');
$pdo->exec("INSERT INTO accounts (owner, balance) VALUES ('Asha', 1000), ('Ravi', 200)");

function transfer(PDO $pdo, int $from, int $to, int $amount): void
{
    $pdo->beginTransaction();
    try {
        $debit = $pdo->prepare('UPDATE accounts SET balance = balance - :a WHERE id = :id');
        $debit->execute(['a' => $amount, 'id' => $from]);          // CHECK constraint fails when overdrawn
        $credit = $pdo->prepare('UPDATE accounts SET balance = balance + :a WHERE id = :id');
        $credit->execute(['a' => $amount, 'id' => $to]);
        $pdo->commit();
    } catch (Throwable $e) {
        $pdo->rollBack();
        throw $e;
    }
}

function balances(PDO $pdo): string
{
    return json_encode($pdo->query('SELECT owner, balance FROM accounts ORDER BY id')->fetchAll(PDO::FETCH_KEY_PAIR));
}

transfer($pdo, 1, 2, 300);
echo balances($pdo), "\n";
try {
    transfer($pdo, 2, 1, 5000);       // Ravi has only 500
} catch (PDOException $e) {
    echo 'transfer failed and was rolled back: ', balances($pdo), "\n";
}
var_dump($pdo->inTransaction());
```

Expected output:

```text
{"Asha":700,"Ravi":500}
transfer failed and was rolled back: {"Asha":700,"Ravi":500}
bool(false)
```

The first transfer commits both updates. In the second one the debit violates the `CHECK (balance >= 0)` constraint, the exception triggers `rollBack`, and both balances are unchanged.

#### Example: Foreign keys, joins and avoiding N+1

```php
<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('PRAGMA foreign_keys = ON');
$pdo->exec('CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL)');
$pdo->exec('CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), total REAL NOT NULL)');
$pdo->exec("INSERT INTO customers (name) VALUES ('Asha'), ('Ravi'), ('Meera')");
$pdo->exec('INSERT INTO orders (customer_id, total) VALUES (1, 50), (1, 70.5), (2, 20)');

$rows = $pdo->query('SELECT c.name, COUNT(o.id) AS orders, COALESCE(SUM(o.total), 0) AS spent
                     FROM customers c LEFT JOIN orders o ON o.customer_id = c.id
                     GROUP BY c.id ORDER BY spent DESC')->fetchAll();
foreach ($rows as $r) {
    printf("%-6s %d orders, %.2f\n", $r['name'], $r['orders'], $r['spent']);
}

try {
    $pdo->exec('INSERT INTO orders (customer_id, total) VALUES (99, 5)');
} catch (PDOException $e) {
    echo 'blocked: ', $e->getMessage(), "\n";
}
```

Expected output:

```text
Asha   2 orders, 120.50
Ravi   1 orders, 20.00
Meera  0 orders, 0.00
blocked: SQLSTATE[23000]: Integrity constraint violation: 19 FOREIGN KEY constraint failed
```

One `LEFT JOIN` with `GROUP BY` produces the whole report in a single query; Meera appears with zero orders. The foreign key rejects an order for a customer that does not exist.

#### Example: A repository class hiding the SQL

```php
<?php
declare(strict_types=1);

final class UserRepository
{
    public function __construct(private PDO $pdo) {}

    public static function inMemory(): self
    {
        $pdo = new PDO('sqlite::memory:', null, null, [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        ]);
        $pdo->exec('CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1)');
        return new self($pdo);
    }

    public function add(string $email, string $name): int
    {
        $stmt = $this->pdo->prepare('INSERT INTO users (email, name) VALUES (:email, :name)');
        $stmt->execute(['email' => strtolower($email), 'name' => $name]);
        return (int) $this->pdo->lastInsertId();
    }

    public function findByEmail(string $email): ?array
    {
        $stmt = $this->pdo->prepare('SELECT id, email, name, active FROM users WHERE email = :email');
        $stmt->execute(['email' => strtolower($email)]);
        return $stmt->fetch() ?: null;
    }

    public function deactivate(int $id): bool
    {
        $stmt = $this->pdo->prepare('UPDATE users SET active = 0 WHERE id = :id');
        $stmt->execute(['id' => $id]);
        return $stmt->rowCount() === 1;
    }

    /** @return list<string> */
    public function activeNames(): array
    {
        return $this->pdo->query('SELECT name FROM users WHERE active = 1 ORDER BY name')->fetchAll(PDO::FETCH_COLUMN);
    }
}

$repo = UserRepository::inMemory();
$id = $repo->add('Asha@Example.com', 'Asha');
$repo->add('ravi@example.com', 'Ravi');
echo json_encode($repo->findByEmail('ASHA@example.com')), "\n";
var_dump($repo->findByEmail('nobody@example.com'));
var_dump($repo->deactivate($id), $repo->deactivate(999));
echo implode(',', $repo->activeNames()), "\n";
try {
    $repo->add('ravi@example.com', 'Duplicate');
} catch (PDOException $e) {
    echo "duplicate e-mail refused\n";
}
```

Expected output:

```text
{"id":1,"email":"asha@example.com","name":"Asha","active":1}
NULL
bool(true)
bool(false)
Ravi
duplicate e-mail refused
```

All SQL lives in the class; callers use `add`, `findByEmail` and `deactivate`. E-mails are normalised to lower case in one place, and the unique constraint protects against duplicates.

## Common mistakes

- Forgetting to roll back after an exception, leaving the connection in an open transaction.
- Long transactions that hold locks while waiting for a slow operation.
- Querying inside a loop (N+1) instead of using a join or an `IN` query.
- Using `FLOAT` for money; use integer minor units or `DECIMAL`.
- Forgetting `PRAGMA foreign_keys = ON` in SQLite and thinking foreign keys are enforced.
- Assuming MySQL and SQLite accept the same DDL.
