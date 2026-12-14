CREATE TABLE authors (author_id integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE books (
    book_id   integer PRIMARY KEY,
    title     text NOT NULL,
    author_id integer REFERENCES authors (author_id)
);
INSERT INTO authors VALUES (1, 'Chinua Achebe');
INSERT INTO books VALUES (1, 'Things Fall Apart', 1);

TRUNCATE books;
SELECT count(*) AS books_left FROM books;

-- books still has a foreign key pointing at authors.
DROP TABLE authors;
