CREATE TABLE support_tickets (
    ticket_id   integer PRIMARY KEY,
    subject     text    NOT NULL,
    priority    integer NOT NULL CHECK (priority BETWEEN 1 AND 5),
    assignee    text,
    status      text    NOT NULL CHECK (status IN ('open', 'in_progress', 'closed')),
    created_day date    NOT NULL
);

INSERT INTO support_tickets VALUES
    (1, 'Checkout timeout on mobile', 1, 'Asha', 'open', DATE '2026-12-01'),
    (2, 'Update FAQ link', 4, NULL, 'open', DATE '2026-12-02'),
    (3, 'Gateway TIMEOUT under load', 2, 'Bilal', 'in_progress', DATE '2026-12-01'),
    (4, 'Export CSV missing header', 2, NULL, 'open', DATE '2026-12-03'),
    (5, 'Old TLS certificate warning', 1, 'Cara', 'closed', DATE '2026-11-28'),
    (6, 'Dark mode contrast tweak', 5, 'Asha', 'open', DATE '2026-12-04');

-- Report 1: urgent or unassigned active tickets
SELECT ticket_id, priority, COALESCE(assignee, 'Unassigned') AS owner, subject
FROM support_tickets
WHERE status IS DISTINCT FROM 'closed'
  AND (priority <= 2 OR assignee IS NULL)
ORDER BY priority ASC, created_day ASC, ticket_id ASC;

-- Report 2: case-insensitive keyword search
SELECT ticket_id, status, subject
FROM support_tickets
WHERE subject ILIKE '%timeout%'
ORDER BY ticket_id;

-- Report 3: page 2 (rows 3 and 4)
SELECT ticket_id, priority, subject
FROM support_tickets
ORDER BY priority ASC, ticket_id ASC
LIMIT 2 OFFSET 2;
