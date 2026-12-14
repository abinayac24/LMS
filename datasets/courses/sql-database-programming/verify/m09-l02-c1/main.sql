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
