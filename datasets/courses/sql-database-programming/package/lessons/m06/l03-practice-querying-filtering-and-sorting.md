## Learning objectives

By the end of this practice lesson you will be able to:

- combine `WHERE`, `ILIKE`, `BETWEEN`, `IS DISTINCT FROM`, and `COALESCE` accurately,
- write deterministic multi-column sorts with `NULLS LAST` and tie-breakers,
- diagnose `AND`/`OR` precedence bugs and `= NULL` filtering mistakes.

## Exercise 1 (beginner): Filtering ranges and lists

Query products priced between `1000` and `5000` cents in categories `('audio', 'video')` sorted by price descending, then name ascending.

## Exercise 2 (intermediate): Safe NULL replacement and search

Find customers whose `city` is `IS DISTINCT FROM 'Remote'` and whose `name` contains `'ra'` case-insensitively (`ILIKE`).

## Exercise 3 (intermediate): `NOT IN` NULL trap!

Show why `WHERE id NOT IN (1, NULL)` returns **zero rows** (because `x <> NULL` is `UNKNOWN`), whereas `WHERE NOT EXISTS` or `WHERE id IS DISTINCT FROM ...` handles `NULL`s safely.

## Exercise 4 (debugging): Broken AND/OR precedence

```sql
SELECT * FROM users WHERE role = 'admin' OR role = 'editor' AND active = true;
```

Because `AND` binds tighter than `OR`, inactive admins slip through! Wrap the `OR` branch: `WHERE (role = 'admin' OR role = 'editor') AND active = true`.

## Exercise 5 (advanced): Real-world scenario, leaderboard with tie-breaking & keyset page

Sort a leaderboard by `score DESC NULLS LAST, user_id DESC` and fetch page 2 after cursor `(score=90, user_id=4)` using tuple comparison `(score, user_id) < (90, 4)`.

## Self-check challenge

Test rewriting the `NOT IN (1, NULL)` query using `NOT EXISTS` and verify it accurately returns rows `(2)` and `(3)` where `IN`/`NOT IN` silently failed. Check also that `ORDER BY points DESC NULLS LAST, player_id ASC` places `'echo'` (`NULL` points) at the very bottom.

#### Example: Solutions 1, 2, 3 & 5: filtering, NOT IN trap, keyset pagination

```sql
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
```

Expected output:

```text
 user_id | name |  city   
---------+------+---------
       3 | Cara | Unknown
(1 row)

 user_id |   name   | score 
---------+----------+-------
       3 | Cara     |    90
       1 | Asha Rao |    90
(2 rows)
```

- Cara (`role='admin'`, `active=true`, `city=NULL`, `name='Cara'`) matches all four conditions in the first query.
- Keyset cursor `(score, user_id) < (90, 4)` jumps straight to `(90, 3)` (Cara) and `(90, 1)` (Asha) without `OFFSET`.
