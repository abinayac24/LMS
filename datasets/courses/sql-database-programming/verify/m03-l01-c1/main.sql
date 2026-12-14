SELECT 0.1::numeric + 0.2::numeric                   AS numeric_sum,
       (0.1::numeric + 0.2::numeric) = 0.3           AS numeric_equal,
       0.1::double precision + 0.2::double precision = 0.3::double precision AS float_equal;

CREATE TABLE prices (item text, amount numeric(8,2), weight_kg real);
INSERT INTO prices VALUES ('Tea', 3.456, 0.25), ('Rice', 12, 5);
SELECT item, amount, weight_kg, amount * 3 AS three_items
FROM prices
ORDER BY item;
