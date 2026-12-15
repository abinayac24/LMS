<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('CREATE TABLE accounts (id INTEGER PRIMARY KEY, owner TEXT, balance INTEGER NOT NULL CHECK (balance >= 0))');
$pdo->exec("INSERT INTO accounts (owner, balance) VALUES ('Asha', 1000), ('Ravi', 200)");

function transfer(PDO $pdo, int $from, int $to, int $amount): void
{
    $pdo->beginTransaction();
    try {
        $debit = $pdo->prepare('UPDATE accounts SET balance = balance - :a WHERE id = :id');
        $debit->execute(['a' => $amount, 'id' => $from]);          // CHECK constraint fails when overdrawn
        $credit = $pdo->prepare('UPDATE accounts SET balance = balance + :a WHERE id = :id');
        $credit->execute(['a' => $amount, 'id' => $to]);
        $pdo->commit();
    } catch (Throwable $e) {
        $pdo->rollBack();
        throw $e;
    }
}

function balances(PDO $pdo): string
{
    return json_encode($pdo->query('SELECT owner, balance FROM accounts ORDER BY id')->fetchAll(PDO::FETCH_KEY_PAIR));
}

transfer($pdo, 1, 2, 300);
echo balances($pdo), "\n";
try {
    transfer($pdo, 2, 1, 5000);       // Ravi has only 500
} catch (PDOException $e) {
    echo 'transfer failed and was rolled back: ', balances($pdo), "\n";
}
var_dump($pdo->inTransaction());
