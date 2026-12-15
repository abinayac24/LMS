## Learning objectives

- Write safe, parameterised data-access code for realistic tasks.
- Practise transactions, joins and repository design against an in-memory database.

## Beginner

**B1.** Create a `students` table (id, name, grade) in SQLite memory, insert five rows with a prepared statement and print them sorted by grade.

**B2.** Write `count_by_grade(PDO $pdo): array` using `GROUP BY` and `FETCH_KEY_PAIR`.

## Intermediate

**I1.** Write `search_students(PDO $pdo, string $term): array` that finds names containing the term (case-insensitive) using a bound `LIKE` pattern.

**I2.** Write `update_grade(PDO $pdo, int $id, int $grade): bool` that validates the grade (0-100) and returns whether a row was changed.

## Advanced

**A1.** Implement an order placement function that, in one transaction, inserts an order, inserts its lines, reduces the stock of every product and rolls back if any product has too little stock.

## Debugging exercise

```php
$name = $_GET['name'];
$result = $pdo->query("SELECT * FROM users WHERE name = '$name'");
```

**What is wrong?** The query is built by concatenating user input, so it is open to SQL injection. Replace it with `prepare('SELECT * FROM users WHERE name = :name')` and `execute(['name' => $name])`, and also select only the columns you need instead of `*`.

## Real-world scenario: course enrolment

Students enrol in courses with a limited number of seats. Enrolling must check the seat count and add the enrolment in one transaction so that two students cannot take the last seat at the same time.

#### Example: B1/B2 solution

```php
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
```

Expected output:

```text
Asha  90
Meera 90
Ravi  75
Zoya  75
Kabir 60
{"90":2,"75":2,"60":1}
```

Ties on grade are ordered by name. `FETCH_KEY_PAIR` turns the two-column result into a grade-to-count map.

#### Example: I1/I2 solution

```php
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
```

Expected output:

```text
["Meera","Rani","Ravi"][]
bool(true)
bool(false)
bool(false)
Grade must be 0-100
```

`LIKE` is case-insensitive for ASCII in SQLite, so `RA` matches Meera, Rani and Ravi. The `%` the user typed is escaped, so it matches nothing instead of everything. The second identical update changes no row.

#### Example: A1 solution: place an order in one transaction

```php
<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, price REAL, stock INTEGER NOT NULL CHECK (stock >= 0))');
$pdo->exec('CREATE TABLE orders (id INTEGER PRIMARY KEY AUTOINCREMENT, customer TEXT)');
$pdo->exec('CREATE TABLE order_lines (order_id INTEGER, product_id INTEGER, qty INTEGER, price REAL)');
$pdo->exec("INSERT INTO products (name, price, stock) VALUES ('Pen', 1.5, 10), ('Lamp', 22, 2)");

function place_order(PDO $pdo, string $customer, array $items): int
{
    $pdo->beginTransaction();
    try {
        $pdo->prepare('INSERT INTO orders (customer) VALUES (?)')->execute([$customer]);
        $orderId = (int) $pdo->lastInsertId();
        $price = $pdo->prepare('SELECT price FROM products WHERE id = ?');
        $line = $pdo->prepare('INSERT INTO order_lines (order_id, product_id, qty, price) VALUES (?, ?, ?, ?)');
        $reduce = $pdo->prepare('UPDATE products SET stock = stock - ? WHERE id = ?');
        foreach ($items as $productId => $qty) {
            $price->execute([$productId]);
            $p = $price->fetchColumn();
            if ($p === false) { throw new DomainException("Unknown product $productId"); }
            $line->execute([$orderId, $productId, $qty, $p]);
            $reduce->execute([$qty, $productId]);            // the CHECK constraint refuses negative stock
        }
        $pdo->commit();
        return $orderId;
    } catch (Throwable $e) {
        $pdo->rollBack();
        throw $e;
    }
}

echo 'order ', place_order($pdo, 'Asha', [1 => 4, 2 => 1]), " placed\n";
try {
    place_order($pdo, 'Ravi', [1 => 2, 2 => 5]);
} catch (PDOException $e) {
    echo "second order rolled back\n";
}
echo json_encode($pdo->query('SELECT name, stock FROM products ORDER BY id')->fetchAll(PDO::FETCH_KEY_PAIR)), "\n";
echo $pdo->query('SELECT COUNT(*) FROM orders')->fetchColumn(), ' order, ', $pdo->query('SELECT COUNT(*) FROM order_lines')->fetchColumn(), " lines\n";
```

Expected output:

```text
order 1 placed
second order rolled back
{"Pen":6,"Lamp":1}
1 order, 2 lines
```

The second order fails on its second line (not enough lamps) and everything it did, including the order row and the pen stock reduction, is rolled back. Only the first order remains.

#### Example: Scenario solution: enrolment with limited seats

```php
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
```

Expected output:

```text
Asha: enrolled
Ravi: enrolled
Asha: course full
Meera: course full
seats left: 0
```

The conditional `UPDATE ... WHERE seats > 0` claims a seat atomically, so two requests cannot both take the last one. A duplicate enrolment violates the unique constraint, and the rollback gives the seat back.
