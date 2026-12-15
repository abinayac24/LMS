<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT NOT NULL, grade INTEGER NOT NULL)');
$pdo->exec("INSERT INTO students (name, grade) VALUES ('Asha', 90), ('Ravi', 75), ('Meera', 88), ('Rani', 60)");

function search_students(PDO $pdo, string $term): array
{
    $escaped = addcslashes($term, '%_\\');
    $stmt = $pdo->prepare("SELECT name FROM students WHERE name LIKE :p ESCAPE '\\' ORDER BY name");
    $stmt->execute(['p' => '%' . $escaped . '%']);
    return $stmt->fetchAll(PDO::FETCH_COLUMN);
}

function update_grade(PDO $pdo, int $id, int $grade): bool
{
    if ($grade < 0 || $grade > 100) {
        throw new InvalidArgumentException('Grade must be 0-100');
    }
    $stmt = $pdo->prepare('UPDATE students SET grade = :g WHERE id = :id AND grade <> :g');
    $stmt->execute(['g' => $grade, 'id' => $id]);
    return $stmt->rowCount() === 1;
}

echo json_encode(search_students($pdo, 'RA')), json_encode(search_students($pdo, '%')), "\n";
var_dump(update_grade($pdo, 2, 80), update_grade($pdo, 2, 80), update_grade($pdo, 99, 50));
try {
    update_grade($pdo, 1, 101);
} catch (InvalidArgumentException $e) {
    echo $e->getMessage(), "\n";
}
