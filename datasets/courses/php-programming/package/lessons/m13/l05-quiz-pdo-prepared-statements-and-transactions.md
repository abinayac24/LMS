## Learning objectives

- Check your understanding of PDO, injection defences and transactions.
- Explain which database tool to use for each kind of problem.

## Questions

**Q1.** *(Multiple choice (one answer))* Which option makes PDO throw exceptions on SQL errors?

- A. PDO::ATTR_EMULATE_PREPARES
- B. PDO::ATTR_TIMEOUT
- C. PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION
- D. PDO::ATTR_PERSISTENT

**Q2.** *(True or false)* A prepared statement protects against SQL injection in the table name.

- True
- False

**Q3.** *(Multiple choice (one answer))* What does `rollBack()` do?

- A. Commits the changes
- B. Undoes the changes of the open transaction
- C. Closes the connection
- D. Restarts the script

**Q4.** *(Multiple choice (several answers))* Which of these prevent SQL injection?

- A. Prepared statements
- B. addslashes()
- C. JavaScript validation in the browser
- D. Allow list for column names

**Q5.** *(Fill in the blank)* To read the first column of the next row as a single value use `$stmt->___()`.

**Q6.** *(Find the bug)* A developer calls `$stmt->execute([':name' => 'A'])` for `WHERE name = ? AND city = ?`. What is wrong?

**Q7.** *(Short answer)* What is the N+1 query problem?

**Q8.** *(Predict the output)* What does this print?

```php
$pdo->exec("CREATE TABLE t (n INT)"); $pdo->exec('INSERT INTO t VALUES (1),(2),(3)');
$s = $pdo->prepare('UPDATE t SET n = n + 1 WHERE n > ?'); $s->execute([1]);
echo $s->rowCount();
```

**Q9.** *(True or false)* SQLite enforces foreign keys by default in every connection.

- True
- False

---

## Answer key

Try every question before reading this part.

**Q1.** C (PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION)  
`PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION` is the recommended setting.

**Q2.** False  
Placeholders stand for values only; identifiers must come from an allow list.

**Q3.** B (Undoes the changes of the open transaction)  
It undoes every change made since `beginTransaction()`.

**Q4.** A (Prepared statements), D (Allow list for column names)  
Prepared statements with bound values and an allow list for identifiers work. `addslashes` is not a reliable defence and client-side checks can be bypassed.

**Q5.** fetchColumn  
`fetchColumn()` is ideal for `COUNT(*)` and similar single-value queries.

**Q6.** Named keys were given to positional placeholders and there is one value for two placeholders.  
Use either named or positional placeholders and give as many values as placeholders.

**Q7.** Running one query for a list and then one extra query per row, instead of using a join or one `IN` query.  
It multiplies round trips and slows pages down as data grows.

**Q8.** 2  
`rowCount()` returns the number of rows an UPDATE changed.

**Q9.** False  
Run `PRAGMA foreign_keys = ON` after connecting.
