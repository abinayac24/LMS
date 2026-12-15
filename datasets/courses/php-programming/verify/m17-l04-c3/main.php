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
