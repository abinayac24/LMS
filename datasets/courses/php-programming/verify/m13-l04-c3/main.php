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
