CREATE TABLE scores (
    player_id integer PRIMARY KEY,
    handle    text NOT NULL,
    points    integer
);

INSERT INTO scores VALUES
    (1, 'nova', 95),
    (2, 'echo', NULL),
    (3, 'zephyr', 95),
    (4, 'apex', 80),
    (5, 'pulse', 70);

-- Top 3 ranked players with NULLs pushed to the bottom
SELECT player_id, handle, points
FROM scores
ORDER BY points DESC NULLS LAST, player_id ASC
FETCH FIRST 3 ROWS ONLY;

-- Keyset pagination: next page after (points=95, player_id=3)
SELECT player_id, handle, points
FROM scores
WHERE points IS NOT NULL
  AND (points, player_id) < (95, 3)
ORDER BY points DESC, player_id DESC
LIMIT 2;
