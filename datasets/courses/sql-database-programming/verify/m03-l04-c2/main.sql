CREATE TABLE invoices (invoice_no text, issued date, due_days integer, amount numeric(10,2));
INSERT INTO invoices VALUES
    ('INV-001', '2026-02-10', 30, 1000.00),
    ('INV-002', '2026-02-20', 15,  249.99),
    ('INV-003', '2026-03-01', 45,   80.50);

SELECT invoice_no,
       issued + due_days          AS due_date,
       amount,
       round(amount * 1.18, 2)    AS amount_with_tax
FROM invoices
ORDER BY invoice_no;
