CREATE TABLE categories (
    cat_id    integer PRIMARY KEY,
    name      text NOT NULL,
    parent_id integer REFERENCES categories (cat_id)
);

INSERT INTO categories VALUES
    (1, 'Electronics', NULL),
    (2, 'Computers', 1),
    (3, 'Laptops', 2),
    (4, 'Desktops', 2),
    (5, 'Audio', 1);

WITH RECURSIVE tree AS (
    SELECT cat_id, name, parent_id, 0 AS depth, name::text AS path
    FROM categories
    WHERE parent_id IS NULL
    UNION ALL
    SELECT c.cat_id, c.name, c.parent_id, t.depth + 1, t.path || ' > ' || c.name
    FROM categories c
    JOIN tree t ON t.cat_id = c.parent_id
    WHERE t.depth < 10
)
SELECT cat_id, depth, path
FROM tree
ORDER BY path;
