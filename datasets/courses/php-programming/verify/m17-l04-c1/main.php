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
