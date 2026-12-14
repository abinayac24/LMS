CREATE TABLE authors (author_id integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE books (book_id integer PRIMARY KEY, title text NOT NULL);
CREATE TABLE book_authors (
    book_id   integer REFERENCES books (book_id),
    author_id integer REFERENCES authors (author_id),
    PRIMARY KEY (book_id, author_id)
);

INSERT INTO authors VALUES (1, 'Martin'), (2, 'Fowler');
INSERT INTO books VALUES (10, 'Clean Code'), (11, 'Refactoring'), (12, 'Co-Authored');
INSERT INTO book_authors VALUES (10, 1), (11, 2), (12, 1), (12, 2);

SELECT b.title, STRING_AGG(a.name, ' & ' ORDER BY a.name) AS authors
FROM books b
JOIN book_authors ba ON ba.book_id = b.book_id
JOIN authors a ON a.author_id = ba.author_id
GROUP BY b.book_id, b.title
ORDER BY b.book_id;

-- Set reconciliation: authors in system A vs system B
SELECT name FROM (VALUES ('Martin'), ('Fowler'), ('Knuth')) AS a(name)
EXCEPT
SELECT name FROM authors
ORDER BY name;
