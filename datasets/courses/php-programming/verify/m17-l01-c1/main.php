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
