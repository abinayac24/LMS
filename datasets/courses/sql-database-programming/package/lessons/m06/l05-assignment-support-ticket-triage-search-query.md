## Learning objectives

- build accurate multi-condition filtering queries combining `ILIKE`, `IN`, `BETWEEN`, `IS DISTINCT FROM`, and `COALESCE`,
- implement deterministic sorting (`NULLS LAST`) and clean pagination,
- avoid `AND`/`OR` precedence traps and `NULL` comparison pitfalls.

## Design notes and edge cases

Create a `support_tickets` table with priority (`1..5`), `assignee` (nullable), `status`, `created_day`, and `subject`. Write three clean triage reports: (1) urgent open/unassigned tickets sorted with `NULLS LAST` and tie-breaker, (2) keyword search across `subject` using `ILIKE`, and (3) deterministic page 2 (`LIMIT 2 OFFSET 2`) of active tickets.

## Assignment: Support ticket triage queries

Create and seed `support_tickets` and write three triage `SELECT` queries covering `IS DISTINCT FROM`, `COALESCE`, `ILIKE`, `NULLS LAST`, and `LIMIT/OFFSET`.

### Requirements

1. Create `support_tickets (ticket_id PK, subject, priority 1..5, assignee nullable, status, created_day date)`.
2. Insert at least 6 varied tickets including unassigned (`NULL`) and `'closed'` tickets.
3. Report 1: Active tickets (`status IS DISTINCT FROM 'closed'`) where `priority <= 2 OR assignee IS NULL`, showing `COALESCE(assignee, 'Unassigned')`, sorted by `priority ASC, created_day ASC, ticket_id ASC`.
4. Report 2: Case-insensitive search (`ILIKE '%timeout%'`) displaying priority and status.
5. Report 3: Page 2 (`LIMIT 2 OFFSET 2`) of all tickets sorted by `priority ASC, ticket_id ASC`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Schema and varied seed data | 20 |
| Correct NULL & precedence handling in Report 1 | 30 |
| ILIKE search in Report 2 | 20 |
| Deterministic pagination in Report 3 | 20 |
| Comments & readability | 10 |

### Hints

- Include `ticket_id ASC` at the end of every `ORDER BY` to guarantee deterministic tie-breaking.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Ticket triage reference solution

```sql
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
```

Expected output:

```text
 ticket_id | priority |   owner    |          subject           
-----------+----------+------------+----------------------------
         1 |        1 | Asha       | Checkout timeout on mobile
         3 |        2 | Bilal      | Gateway TIMEOUT under load
         4 |        2 | Unassigned | Export CSV missing header
         2 |        4 | Unassigned | Update FAQ link
(4 rows)

 ticket_id |   status    |          subject           
-----------+-------------+----------------------------
         1 | open        | Checkout timeout on mobile
         3 | in_progress | Gateway TIMEOUT under load
(2 rows)

 ticket_id | priority |          subject           
-----------+----------+----------------------------
         3 |        2 | Gateway TIMEOUT under load
         4 |        2 | Export CSV missing header
(2 rows)
```

- Report 1 excludes ticket 5 (`closed`) and ticket 6 (priority 5 with assigned owner).
- Report 2 matches both lowercase `'timeout'` and uppercase `'TIMEOUT'` via `ILIKE`.
