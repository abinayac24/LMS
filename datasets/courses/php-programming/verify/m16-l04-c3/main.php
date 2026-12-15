<?php
declare(strict_types=1);

interface StudentRepository
{
    public function find(int $id): ?array;
}

final class PdoStudentRepository implements StudentRepository
{
    public function __construct(private PDO $pdo) {}

    public function find(int $id): ?array
    {
        $stmt = $this->pdo->prepare('SELECT id, name FROM students WHERE id = :id');
        $stmt->execute(['id' => $id]);
        return $stmt->fetch(PDO::FETCH_ASSOC) ?: null;
    }
}

final class FakeStudentRepository implements StudentRepository
{
    public function find(int $id): ?array { return $id === 1 ? ['id' => 1, 'name' => 'Test Student'] : null; }
}

final class StudentController
{
    public function __construct(private StudentRepository $students) {}

    public function show(int $id): string
    {
        $s = $this->students->find($id);
        return $s === null ? '404 Not Found' : '200 ' . htmlspecialchars($s['name'], ENT_QUOTES, 'UTF-8');
    }
}

$pdo = new PDO('sqlite::memory:', options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec('CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT)');
$pdo->exec("INSERT INTO students VALUES (1, 'Asha <b>')");

echo (new StudentController(new PdoStudentRepository($pdo)))->show(1), "\n";
echo (new StudentController(new PdoStudentRepository($pdo)))->show(5), "\n";
echo (new StudentController(new FakeStudentRepository()))->show(1), "\n";
