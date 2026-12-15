## Learning objectives

By the end of this lesson you will be able to:

- explain how SQL injection works and why string concatenation is dangerous,
- use prepared statements with named and positional parameters,
- bind values with explicit types and use `execute()` with an array,
- handle dynamic parts such as sort columns and `IN` lists safely.

## SQL injection

When user input is pasted into a SQL string, the input can change the *structure* of the query. A login query built as `"SELECT * FROM users WHERE name = '$name' AND pass = '$pass'"` is broken by the name `admin' --`, which comments out the password check, and a search box can be turned into `'; DROP TABLE users; --`. SQL injection has been among the most damaging web vulnerabilities for two decades, and it is completely avoidable.

## Prepared statements

A **prepared statement** separates the SQL (the structure) from the data (the values). You send the SQL with placeholders to the database, which parses it once, and then send the values separately. The values can never be interpreted as SQL, whatever characters they contain.

```php
$stmt = $pdo->prepare('SELECT * FROM users WHERE email = :email AND active = :active');
$stmt->execute(['email' => $email, 'active' => 1]);
$user = $stmt->fetch();
```

Use **named** placeholders (`:email`) for readability or **positional** ones (`?`) for short statements, never both in one statement. `execute()` accepts an array of values; `bindValue($param, $value, PDO::PARAM_INT)` sets the type explicitly, which matters for `LIMIT` clauses on some drivers. A prepared statement can be executed many times with different values, which is also faster for bulk inserts.

## What cannot be a placeholder

Placeholders stand for **values**, not for identifiers or keywords. You cannot bind a table name, a column name, `ASC`/`DESC` or the number of items in an `IN (...)` list. For these, choose from an **allow list** in PHP: map the user's choice to a fixed string (`['name' => 'name', 'price' => 'price'][$sort] ?? 'name'`) and build the SQL from your own constants. For an `IN` list generate one `?` per element with `implode(',', array_fill(0, count($ids), '?'))`.

## LIKE and wildcards

Bind the whole pattern as a value (`'%' . $term . '%'`), and escape `%` and `_` in the term if the user should not control wildcards. The value is still safely bound.

## Other defences

Run the application with a database user that has only the privileges it needs, validate input before it reaches the query, hash passwords (`password_hash`), and never show raw database errors to visitors. Prepared statements are the primary defence; the others limit damage.

#### Example: Injection versus a prepared statement

```php
<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, password TEXT)');
$pdo->exec("INSERT INTO users (name, password) VALUES ('admin', 'x9f!secret'), ('asha', 'pass123')");

$name = "admin' --";            // attacker input
$pass = 'wrong';

$unsafe = "SELECT id, name FROM users WHERE name = '$name' AND password = '$pass'";
echo "SQL: $unsafe\n";
echo 'unsafe rows: ', count($pdo->query($unsafe)->fetchAll()), "\n";

$stmt = $pdo->prepare('SELECT id, name FROM users WHERE name = :name AND password = :password');
$stmt->execute(['name' => $name, 'password' => $pass]);
echo 'prepared rows: ', count($stmt->fetchAll()), "\n";
```

Expected output:

```text
SQL: SELECT id, name FROM users WHERE name = 'admin' --' AND password = 'wrong'
unsafe rows: 1
prepared rows: 0
```

In the unsafe version the quote ends the string and `--` comments out the password test, so the attacker logs in as `admin`. The prepared version treats the whole text as a name that does not exist. (Real applications must also store only password hashes, never plain text.)

#### Example: Named and positional parameters, reuse and typed binding

```php
<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT, price REAL, qty INTEGER)');

$insert = $pdo->prepare('INSERT INTO items (name, price, qty) VALUES (:name, :price, :qty)');
foreach ([['Pen', 1.5, 100], ['Book', 12.0, 20], ['Lamp', 22.0, 5], ['Bag', 30.0, 8]] as [$n, $p, $q]) {
    $insert->execute(['name' => $n, 'price' => $p, 'qty' => $q]);
}

$cheap = $pdo->prepare('SELECT name FROM items WHERE price < ? AND qty > ? ORDER BY name');
$cheap->execute([25, 6]);
echo implode(', ', $cheap->fetchAll(PDO::FETCH_COLUMN)), "\n";

$page = $pdo->prepare('SELECT name FROM items ORDER BY id LIMIT :limit OFFSET :offset');
$page->bindValue(':limit', 2, PDO::PARAM_INT);
$page->bindValue(':offset', 1, PDO::PARAM_INT);
$page->execute();
echo implode(', ', $page->fetchAll(PDO::FETCH_COLUMN)), "\n";

$update = $pdo->prepare('UPDATE items SET qty = qty - :n WHERE name = :name');
$update->execute(['n' => 3, 'name' => 'Lamp']);
echo 'rows changed: ', $update->rowCount(), "\n";
echo $pdo->query("SELECT qty FROM items WHERE name = 'Lamp'")->fetchColumn(), "\n";
```

Expected output:

```text
Book, Pen
Book, Lamp
rows changed: 1
2
```

The insert statement is prepared once and executed four times. `bindValue` with `PDO::PARAM_INT` sets the type of the `LIMIT` and `OFFSET` values. `rowCount()` reports the number of rows an UPDATE changed.

#### Example: Dynamic ORDER BY and IN lists with an allow list

```php
<?php
declare(strict_types=1);

$pdo = new PDO('sqlite::memory:', null, null, [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
]);
$pdo->exec('CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT, price REAL)');
$pdo->exec("INSERT INTO books (title, price) VALUES ('Zen', 9.5), ('Alpha', 20), ('Moon', 15), ('Beta', 5)");

function list_books(PDO $pdo, string $sort, string $dir): array
{
    $columns = ['title' => 'title', 'price' => 'price'];
    $order = $columns[$sort] ?? 'title';                       // allow list, never the raw input
    $direction = strtolower($dir) === 'desc' ? 'DESC' : 'ASC';
    return $pdo->query("SELECT title FROM books ORDER BY $order $direction")->fetchAll(PDO::FETCH_COLUMN);
}

echo implode(',', list_books($pdo, 'price', 'desc')), "\n";
echo implode(',', list_books($pdo, 'price; DROP TABLE books', 'sideways')), "\n";

function books_by_ids(PDO $pdo, array $ids): array
{
    if ($ids === []) { return []; }
    $marks = implode(',', array_fill(0, count($ids), '?'));
    $stmt = $pdo->prepare("SELECT title FROM books WHERE id IN ($marks) ORDER BY id");
    $stmt->execute(array_values($ids));
    return $stmt->fetchAll(PDO::FETCH_COLUMN);
}
echo implode(',', books_by_ids($pdo, [1, 3, 4])), "\n";
var_dump(books_by_ids($pdo, []));
```

Expected output:

```text
Alpha,Moon,Zen,Beta
Alpha,Beta,Moon,Zen
Zen,Moon,Beta
array(0) {
}
```

The injected sort value is not in the allow list, so it falls back to `title` and the sideways direction to `ASC`. For the `IN` list one placeholder per id is generated and the ids are bound as values; an empty list is handled before the SQL is built.

## Common mistakes

- Using `$pdo->query("... $variable ...")` for anything that contains input.
- Believing that `addslashes` or manual escaping is enough.
- Trying to bind a column name or `ASC`/`DESC` as a parameter.
- Mixing named and positional placeholders in one statement.
- Passing an associative array with wrong keys to `execute()` (the error message names the missing parameter).
