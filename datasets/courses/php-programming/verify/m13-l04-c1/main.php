<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT NOT NULL, grade INTEGER NOT NULL)');
$insert = $pdo->prepare('INSERT INTO students (name, grade) VALUES (?, ?)');
foreach ([['Asha', 90], ['Ravi', 75], ['Meera', 90], ['Kabir', 60], ['Zoya', 75]] as $row) {
    $insert->execute($row);
}

foreach ($pdo->query('SELECT name, grade FROM students ORDER BY grade DESC, name') as $s) {
    echo str_pad($s['name'], 6), $s['grade'], "\n";
}

function count_by_grade(PDO $pdo): array
{
    return $pdo->query('SELECT grade, COUNT(*) FROM students GROUP BY grade ORDER BY grade DESC')->fetchAll(PDO::FETCH_KEY_PAIR);
}
echo json_encode(count_by_grade($pdo)), "\n";
