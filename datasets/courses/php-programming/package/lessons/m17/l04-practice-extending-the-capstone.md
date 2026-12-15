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

#### Example: B2 and I1 solution

```php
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
```

Expected output:

```text
HD-000042 HD-123456
comment id 1
OutOfBoundsException: Ticket not found
Conflict: Closed tickets accept no comments
InvalidArgumentException: Comment must have 1-2000 characters
comment id 2
```

The checks follow the same order as in the service: validate the input, find the ticket and its owner (a foreign ticket looks like a missing one), check the status, then write.

#### Example: I2 solution: escaped LIKE search with pagination

```php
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
```

Expected output:

```text
[{"id":1,"title":"Wi-Fi down","status":"open"},{"id":2,"title":"Wi-Fi slow","status":"closed"}]
[{"id":1,"title":"Wi-Fi down","status":"open"},{"id":5,"title":"Wifi login","status":"open"}]
[]
[{"id":4,"title":"100% CPU on lab PC","status":"open"}]
[]
```

Searching for `%` finds only the title that really contains a percent sign, because the wildcard is escaped. The injection attempt is treated as text and finds nothing.

#### Example: A1 solution: optimistic locking with a version column

```php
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
```

Expected output:

```text
A saves, new version 2
B: The ticket was changed by someone else; reload and try again
stored: Edited by A v2
```

Both editors loaded version 1. The first update succeeds and bumps the version, so the second finds no matching row and is rejected instead of silently overwriting the first edit.
