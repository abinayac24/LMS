<?php
declare(strict_types=1);

final class OutOfStockException extends DomainException {}

final class BookRepository
{
    public function __construct(private PDO $pdo) {}

    public static function create(): self
    {
        $pdo = new PDO('sqlite::memory:', null, null, [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        ]);
        $pdo->exec('PRAGMA foreign_keys = ON');
        $pdo->exec('CREATE TABLE authors (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE)');
        $pdo->exec('CREATE TABLE books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            isbn TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            price REAL NOT NULL CHECK (price > 0),
            stock INTEGER NOT NULL CHECK (stock >= 0),
            author_id INTEGER NOT NULL REFERENCES authors(id))');
        $pdo->exec('CREATE TABLE sales (id INTEGER PRIMARY KEY AUTOINCREMENT, book_id INTEGER NOT NULL REFERENCES books(id), qty INTEGER NOT NULL, price REAL NOT NULL)');
        return new self($pdo);
    }

    public function pdo(): PDO { return $this->pdo; }

    public function add(string $isbn, string $title, string $author, float $price, int $stock): int
    {
        $this->pdo->prepare('INSERT OR IGNORE INTO authors (name) VALUES (?)')->execute([$author]);
        $authorId = $this->pdo->prepare('SELECT id FROM authors WHERE name = ?');
        $authorId->execute([$author]);
        $stmt = $this->pdo->prepare('INSERT INTO books (isbn, title, price, stock, author_id) VALUES (?, ?, ?, ?, ?)');
        $stmt->execute([$isbn, $title, $price, $stock, $authorId->fetchColumn()]);
        return (int) $this->pdo->lastInsertId();
    }

    public function findByIsbn(string $isbn): ?array
    {
        $stmt = $this->pdo->prepare('SELECT b.isbn, b.title, a.name AS author, b.price, b.stock FROM books b JOIN authors a ON a.id = b.author_id WHERE b.isbn = ?');
        $stmt->execute([$isbn]);
        return $stmt->fetch() ?: null;
    }

    /** @return list<string> */
    public function search(string $term, string $sort = 'title'): array
    {
        $order = ['title' => 'b.title', 'price' => 'b.price'][$sort] ?? 'b.title';
        $stmt = $this->pdo->prepare("SELECT b.title FROM books b JOIN authors a ON a.id = b.author_id WHERE b.title LIKE :t OR a.name LIKE :t ORDER BY $order");
        $stmt->execute(['t' => '%' . $term . '%']);
        return $stmt->fetchAll(PDO::FETCH_COLUMN);
    }

    public function topSellers(int $n): array
    {
        $stmt = $this->pdo->prepare('SELECT b.title, SUM(s.qty) AS sold, ROUND(SUM(s.qty * s.price), 2) AS revenue
            FROM sales s JOIN books b ON b.id = s.book_id GROUP BY b.id ORDER BY sold DESC, b.title LIMIT :n');
        $stmt->bindValue(':n', $n, PDO::PARAM_INT);
        $stmt->execute();
        return $stmt->fetchAll();
    }
}

function sell(PDO $pdo, string $isbn, int $qty): array
{
    $pdo->beginTransaction();
    try {
        $book = $pdo->prepare('SELECT id, title, price FROM books WHERE isbn = ?');
        $book->execute([$isbn]);
        $b = $book->fetch();
        if ($b === false) { throw new DomainException("Unknown ISBN $isbn"); }
        $reduce = $pdo->prepare('UPDATE books SET stock = stock - ? WHERE id = ? AND stock >= ?');
        $reduce->execute([$qty, $b['id'], $qty]);
        if ($reduce->rowCount() === 0) { throw new OutOfStockException("Not enough stock for {$b['title']}"); }
        $pdo->prepare('INSERT INTO sales (book_id, qty, price) VALUES (?, ?, ?)')->execute([$b['id'], $qty, $b['price']]);
        $pdo->commit();
        return ['title' => $b['title'], 'qty' => $qty, 'total' => round($qty * $b['price'], 2)];
    } catch (Throwable $e) {
        $pdo->rollBack();
        throw $e;
    }
}

$repo = BookRepository::create();
$repo->add('111', 'Learning PHP', 'Asha Rao', 30.0, 5);
$repo->add('222', 'PHP Security', 'Ravi Menon', 45.5, 2);
$repo->add('333', 'SQL in Practice', 'Asha Rao', 25.0, 10);
try {
    $repo->add('111', 'Copy', 'Asha Rao', 10.0, 1);
} catch (PDOException $e) {
    echo "duplicate ISBN refused\n";
}
echo json_encode($repo->search('asha', 'price')), ' ', json_encode($repo->search('PHP')), "\n";
echo json_encode(sell($repo->pdo(), '111', 2)), "\n";
echo json_encode(sell($repo->pdo(), '333', 4)), "\n";
foreach ([['222', 3], ['999', 1]] as [$isbn, $qty]) {
    try {
        sell($repo->pdo(), $isbn, $qty);
    } catch (DomainException $e) {
        echo get_class($e), ': ', $e->getMessage(), "\n";
    }
}
echo 'stock of 222 unchanged: ', $repo->findByIsbn('222')['stock'], "\n";
echo json_encode($repo->topSellers(2)), "\n";
