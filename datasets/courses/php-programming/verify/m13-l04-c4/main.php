<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('CREATE TABLE courses (id INTEGER PRIMARY KEY, title TEXT, seats INTEGER NOT NULL)');
$pdo->exec('CREATE TABLE enrolments (course_id INTEGER, student TEXT, UNIQUE (course_id, student))');
$pdo->exec("INSERT INTO courses (id, title, seats) VALUES (1, 'PHP 101', 2)");

function enrol(PDO $pdo, int $course, string $student): string
{
    $pdo->beginTransaction();
    try {
        // claim a seat atomically: the UPDATE succeeds only while seats remain
        $claim = $pdo->prepare('UPDATE courses SET seats = seats - 1 WHERE id = ? AND seats > 0');
        $claim->execute([$course]);
        if ($claim->rowCount() === 0) {
            $pdo->rollBack();
            return "$student: course full";
        }
        $pdo->prepare('INSERT INTO enrolments (course_id, student) VALUES (?, ?)')->execute([$course, $student]);
        $pdo->commit();
        return "$student: enrolled";
    } catch (PDOException $e) {
        $pdo->rollBack();
        return "$student: already enrolled";
    }
}

foreach (['Asha', 'Ravi', 'Asha', 'Meera'] as $s) {
    echo enrol($pdo, 1, $s), "\n";
}
echo 'seats left: ', $pdo->query('SELECT seats FROM courses WHERE id = 1')->fetchColumn(), "\n";
