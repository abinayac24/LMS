## Learning objectives

By the end of this lesson you will be able to:

- combine related tables accurately using `INNER JOIN`, `LEFT JOIN`, `FULL OUTER JOIN`, and `CROSS JOIN`,
- choose `LEFT JOIN` + `WHERE right.id IS NULL` (anti-join) to find unmatched parent rows,
- write **self-joins** (linking a table to itself, such as `employees` -> `manager_id`),
- avoid putting right-table filters in `WHERE` when using a `LEFT JOIN`.

## Join types compared

| Join type | Keeps unmatched left rows? | Keeps unmatched right rows? | Typical use |
|---|---|---|---|
| `INNER JOIN` | No | No | Rows with matching pairs on both sides |
| `LEFT JOIN` | Yes (right columns = `NULL`) | No | Keep all customers even with 0 orders |
| `FULL OUTER JOIN` | Yes | Yes | Reconcile two systems / find diffs on both sides |
| `CROSS JOIN` | Cartesian product ($M \times N$) | — | Generate all `(date, store)` matrix combinations |

## The classic `LEFT JOIN` + `WHERE` bug!

Suppose you want *"all customers and their paid orders (including customers with 0 paid orders)"*. If you write:
```sql
SELECT c.name, o.order_id
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
WHERE o.status = 'paid'; -- BUG: drops customers with 0 orders because NULL <> 'paid'!
```
Filtering `o.status = 'paid'` in `WHERE` turns your `LEFT JOIN` back into an `INNER JOIN`! Put the right-table condition inside the **`ON`** clause instead: `ON o.customer_id = c.customer_id AND o.status = 'paid'`.

## Self-joins

When employees reference their manager (`manager_id REFERENCES employees(emp_id)`), give the table two distinct aliases (`e` for employee, `m` for manager): `FROM employees e LEFT JOIN employees m ON m.emp_id = e.manager_id`. Notice how `LEFT JOIN` ensures the CEO (whose `manager_id` is `NULL`) remains visible instead of vanishing! Keep in mind also that SQL joins default to `INNER JOIN` when you write plain `JOIN`, whereas `LEFT OUTER JOIN` and `LEFT JOIN` are identical in meaning. Always qualify every column in multi-table joins (`e.name`, `d.dept_name`) so adding a same-named column to one table later never creates an ambiguous-column error.

#### Example: LEFT JOIN ON condition, anti-join and self-join

```sql
CREATE TABLE staff (
    emp_id     integer PRIMARY KEY,
    name       text NOT NULL,
    manager_id integer REFERENCES staff (emp_id)
);

CREATE TABLE tasks (
    task_id integer PRIMARY KEY,
    emp_id  integer REFERENCES staff (emp_id),
    done    boolean NOT NULL
);

INSERT INTO staff VALUES (1, 'Asha', NULL), (2, 'Bilal', 1), (3, 'Cara', 1), (4, 'Dev', 2);
INSERT INTO tasks VALUES (10, 2, true), (11, 2, false), (12, 3, true);

-- Self-join: every employee and their manager
SELECT e.name AS employee, COALESCE(m.name, '(CEO)') AS manager
FROM staff e
LEFT JOIN staff m ON m.emp_id = e.manager_id
ORDER BY e.emp_id;

-- LEFT JOIN keeping filter in ON + counting completed tasks per person
SELECT s.name, COUNT(t.task_id) AS completed_tasks
FROM staff s
LEFT JOIN tasks t ON t.emp_id = s.emp_id AND t.done = true
GROUP BY s.emp_id, s.name
ORDER BY s.emp_id;
```

Expected output:

```text
 employee | manager 
----------+---------
 Asha     | (CEO)
 Bilal    | Asha
 Cara     | Asha
 Dev      | Bilal
(4 rows)

 name  | completed_tasks 
-------+-----------------
 Asha  |               0
 Bilal |               1
 Cara  |               1
 Dev   |               0
(4 rows)
```

- Putting `AND t.done = true` inside `ON` keeps Asha (`0`) and Dev (`0`) in the output instead of dropping them.
