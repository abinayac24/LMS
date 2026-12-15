<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$pdo->exec('CREATE TABLE people (id INTEGER PRIMARY KEY, name TEXT, city TEXT)');
$pdo->exec("INSERT INTO people (name, city) VALUES ('Asha','Pune'), ('Ravi','Delhi'), ('Meera','Pune')");

final class Person
{
    public int $id;
    public string $name;
    public string $city;
    public function label(): string { return "{$this->name} ({$this->city})"; }
}

$q = 'SELECT id, name, city FROM people ORDER BY id';
echo json_encode($pdo->query($q)->fetchAll(PDO::FETCH_ASSOC)), "\n";
echo json_encode($pdo->query($q)->fetch(PDO::FETCH_NUM)), "\n";
echo json_encode($pdo->query('SELECT id, name FROM people')->fetchAll(PDO::FETCH_KEY_PAIR)), "\n";
echo json_encode($pdo->query('SELECT name FROM people')->fetchAll(PDO::FETCH_COLUMN)), "\n";
foreach ($pdo->query($q)->fetchAll(PDO::FETCH_CLASS, Person::class) as $p) {
    echo $p->label(), "\n";
}
echo json_encode($pdo->query('SELECT city, COUNT(*) AS n FROM people GROUP BY city ORDER BY city')->fetchAll(PDO::FETCH_GROUP | PDO::FETCH_COLUMN)), "\n";
