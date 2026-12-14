CREATE TABLE tickets (
    ticket_id integer PRIMARY KEY,
    title     text NOT NULL,
    priority  integer NOT NULL,
    assignee  text,
    status    text
);

INSERT INTO tickets VALUES
    (1, 'Database slow on checkout', 1, 'Asha', 'open'),
    (2, 'Fix typo in footer', 3, NULL, 'open'),
    (3, 'CLOUD backup alert', 1, 'Bilal', 'closed'),
    (4, 'API timeout retry', 2, NULL, NULL);

SELECT ticket_id,
       title,
       COALESCE(assignee, 'Unassigned') AS owner
FROM tickets
WHERE (priority <= 2 OR title ILIKE '%cloud%')
  AND status IS DISTINCT FROM 'closed'
ORDER BY ticket_id;
