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
