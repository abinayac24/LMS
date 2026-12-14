CREATE TABLE users (
    user_id integer PRIMARY KEY,
    name    text NOT NULL,
    role    text NOT NULL,
    active  boolean NOT NULL,
    city    text,
    score   integer
);

INSERT INTO users VALUES
    (1, 'Asha Rao', 'admin', false, 'Pune', 90),
    (2, 'Bilal', 'editor', true, 'Remote', 95),
    (3, 'Cara', 'admin', true, NULL, 90),
    (4, 'Devraj', 'viewer', true, 'Delhi', 90),
    (5, 'Elena', 'editor', true, 'Berlin', 75);

-- Ex2 + Ex4 fixed precedence + IS DISTINCT FROM
SELECT user_id, name, COALESCE(city, 'Unknown') AS city
FROM users
WHERE (role = 'admin' OR role = 'editor')
  AND active = true
  AND city IS DISTINCT FROM 'Remote'
  AND name ILIKE '%ra%'
ORDER BY user_id;

-- Ex5 keyset page 2 after cursor (score=90, user_id=4) with DESC, DESC
SELECT user_id, name, score
FROM users
WHERE score IS NOT NULL
  AND (score, user_id) < (90, 4)
ORDER BY score DESC, user_id DESC
LIMIT 2;
