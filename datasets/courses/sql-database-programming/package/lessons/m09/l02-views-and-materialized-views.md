## Learning objectives

By the end of this lesson you will be able to:

- encapsulate reusable `SELECT` logic behind standard views (`CREATE OR REPLACE VIEW`),
- control access to sensitive columns by exposing narrow views instead of base tables,
- decide when to cache expensive aggregations with `CREATE MATERIALIZED VIEW` and `REFRESH MATERIALIZED VIEW`.

## Standard views vs materialized views

A **view** is a saved named query — it stores **no data of its own** and always reflects live changes in the underlying tables. Simple single-table views (without `GROUP BY`, `DISTINCT`, or `LIMIT`) are even automatically updatable in PostgreSQL!

A **materialized view** (supported natively in PostgreSQL) executes its query and **stores the result physically on disk** like a snapshot table so dashboards read it in milliseconds. You can even create indexes on a materialized view! Because its snapshot becomes stale as base tables change, refresh it explicitly with `REFRESH MATERIALIZED VIEW mv_name;` (or `REFRESH MATERIALIZED VIEW CONCURRENTLY mv_name;` when it has a unique index so readers aren't blocked).

## Real-world application and common mistakes

Analytics portals expose `v_monthly_revenue` views so reporting tools never duplicate complex multi-table joins, while HR views hide `salary_cents` columns from general staff. Never stack views 5 levels deep (`v5 -> v4 -> v3 -> v2 -> v1`) — nested views hide join explosions and hurt query planner clarity! Note also that in PostgreSQL 15+, setting `WITH (security_invoker = true)` on a view ensures row-level security and permissions are checked using the *calling user*'s privileges rather than the view creator's. When using `CREATE OR REPLACE VIEW`, remember you can add new columns at the end, yet cannot remove or rename existing columns without dropping and recreating the view.

#### Example: Creating a live view and a refreshable materialized view

```sql
CREATE TABLE invoices (
    inv_id  integer PRIMARY KEY,
    client  text    NOT NULL,
    cents   integer NOT NULL,
    paid    boolean NOT NULL
);

INSERT INTO invoices VALUES (1, 'Acme', 5000, true), (2, 'Acme', 3000, false), (3, 'Beta', 9000, true);

CREATE VIEW v_open_invoices AS
SELECT inv_id, client, cents
FROM invoices
WHERE paid = false;

CREATE MATERIALIZED VIEW mv_client_paid AS
SELECT client, SUM(cents) AS paid_cents
FROM invoices
WHERE paid = true
GROUP BY client;

-- Insert a new paid invoice: live view updates immediately, matview needs REFRESH
INSERT INTO invoices VALUES (4, 'Beta', 1500, true), (5, 'Gamma', 2200, false);

SELECT inv_id, client, cents FROM v_open_invoices ORDER BY inv_id;
SELECT client, paid_cents FROM mv_client_paid ORDER BY client;

REFRESH MATERIALIZED VIEW mv_client_paid;
SELECT client, paid_cents FROM mv_client_paid ORDER BY client;
```

Expected output:

```text
 inv_id | client | cents 
--------+--------+-------
      2 | Acme   |  3000
      5 | Gamma  |  2200
(2 rows)

 client | paid_cents 
--------+------------
 Acme   |       5000
 Beta   |       9000
(2 rows)

 client | paid_cents 
--------+------------
 Acme   |       5000
 Beta   |      10500
(2 rows)
```

- `v_open_invoices` immediately includes new unpaid invoice `5` (`Gamma`).
- `mv_client_paid` stays at `Beta: 9000` until `REFRESH MATERIALIZED VIEW` updates it to `10500`.
