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
