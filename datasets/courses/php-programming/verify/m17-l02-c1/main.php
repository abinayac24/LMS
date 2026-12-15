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
