CREATE TABLE items (item_id integer PRIMARY KEY, cat text NOT NULL, price integer NOT NULL);
INSERT INTO items VALUES (1, 'A', 100), (2, 'A', 200), (3, 'B', 50), (4, 'B', 70);

-- Ex1: above own-category average
SELECT i.item_id, i.cat, i.price
FROM items i
WHERE i.price > (SELECT AVG(i2.price) FROM items i2 WHERE i2.cat = i.cat)
ORDER BY i.item_id;

-- Ex3: restricted public view
CREATE TABLE users (user_id integer PRIMARY KEY, display_name text, email text, password_hash text);
INSERT INTO users VALUES (1, 'Asha', 'asha@x.test', 'hash123');
CREATE VIEW v_public_profiles AS SELECT user_id, display_name FROM users;
SELECT user_id, display_name FROM v_public_profiles;

-- Ex5: latest order per customer
CREATE TABLE buyers (bid integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE purchases (pid integer PRIMARY KEY, bid integer REFERENCES buyers (bid), day date, total integer);
INSERT INTO buyers VALUES (1, 'Asha'), (2, 'Bilal');
INSERT INTO purchases VALUES (10, 1, DATE '2026-12-01', 40), (11, 1, DATE '2026-12-05', 75);

SELECT b.name, lat.day AS last_order_day, lat.total
FROM buyers b
LEFT JOIN LATERAL (
    SELECT p.day, p.total FROM purchases p WHERE p.bid = b.bid ORDER BY p.day DESC, p.pid DESC LIMIT 1
) lat ON true
ORDER BY b.bid;
