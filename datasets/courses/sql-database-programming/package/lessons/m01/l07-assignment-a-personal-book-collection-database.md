## Learning objectives

- Turn a short description into tables with keys and a relationship.
- Write, run and check a complete SQL script.

## Assignment: A personal book collection

You keep a collection of books and lend them to friends. Build a small database for it as a single script
`main.sql` that runs in an empty PostgreSQL 16 database with `psql -X -q -v ON_ERROR_STOP=1 -f main.sql`.

### Requirements

1. Create a table `books` with a surrogate integer primary key, title, author and publication year; the title and author must not be empty (use NOT NULL).
2. Create a table `friends` with an integer primary key and a name.
3. Create a table `loans` that records which friend borrowed which book, using foreign keys to both tables.
4. Insert at least four books, two friends and three loans.
5. Write a query listing every book sorted by author and title.
6. Write a query listing friend name and borrowed book title, sorted by friend name then title.
7. Add a comment above each statement explaining what it does.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Tables created with sensible column types | 20 |
| Primary and foreign keys declared correctly | 25 |
| Sample data inserted and script runs without errors in an empty database | 20 |
| Both queries return the right rows in the right order | 25 |
| Comments and readable formatting | 10 |

### Hints

- Model the loan as its own table: one row per (book, friend).
- Use `ORDER BY author, title` for the first report.
- Join `loans` to `friends` and `books` the same way as the student/course example.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Reference solution: book collection

```sql
-- Books I own.
CREATE TABLE books (
    book_id        integer PRIMARY KEY,
    title          text    NOT NULL,
    author         text    NOT NULL,
    published_year integer
);

-- Friends who borrow books.
CREATE TABLE friends (
    friend_id integer PRIMARY KEY,
    name      text    NOT NULL
);

-- One row per loan; both columns reference the tables above.
CREATE TABLE loans (
    book_id   integer NOT NULL REFERENCES books (book_id),
    friend_id integer NOT NULL REFERENCES friends (friend_id),
    PRIMARY KEY (book_id, friend_id)
);

-- Sample data.
INSERT INTO books VALUES
    (1, 'Pride and Prejudice', 'Jane Austen', 1813),
    (2, 'Emma', 'Jane Austen', 1815),
    (3, 'Things Fall Apart', 'Chinua Achebe', 1958),
    (4, 'The Left Hand of Darkness', 'Ursula K. Le Guin', 1969);

INSERT INTO friends VALUES (1, 'Priya'), (2, 'Daniel');

INSERT INTO loans VALUES (1, 1), (3, 1), (4, 2);

-- Report 1: the collection, by author and title.
SELECT author, title, published_year
FROM books
ORDER BY author, title;

-- Report 2: who has which book.
SELECT f.name AS friend, b.title
FROM loans l
JOIN friends f ON f.friend_id = l.friend_id
JOIN books   b ON b.book_id = l.book_id
ORDER BY f.name, b.title;
```

Expected output:

```text
      author       |           title           | published_year 
-------------------+---------------------------+----------------
 Chinua Achebe     | Things Fall Apart         |           1958
 Jane Austen       | Emma                      |           1815
 Jane Austen       | Pride and Prejudice       |           1813
 Ursula K. Le Guin | The Left Hand of Darkness |           1969
(4 rows)

 friend |           title           
--------+---------------------------
 Daniel | The Left Hand of Darkness
 Priya  | Pride and Prejudice
 Priya  | Things Fall Apart
(3 rows)
```

- The two reports use `ORDER BY` so the output is the same on every run.
- A real lending system would also record the loan date and return date; module 3 introduces the `date` type.
