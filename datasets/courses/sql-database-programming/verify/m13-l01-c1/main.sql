CREATE TABLE seats (
    seat_no text PRIMARY KEY,
    holder  text
);

INSERT INTO seats VALUES ('1A', NULL), ('1B', NULL);

-- Failed transaction rolled back completely
BEGIN;
UPDATE seats SET holder = 'Asha' WHERE seat_no = '1A';
ROLLBACK;

-- Transaction using SAVEPOINT for partial undo
BEGIN;
UPDATE seats SET holder = 'Bilal' WHERE seat_no = '1A';
SAVEPOINT after_1a;
UPDATE seats SET holder = 'Temp' WHERE seat_no = '1B';
ROLLBACK TO SAVEPOINT after_1a;
UPDATE seats SET holder = 'Cara' WHERE seat_no = '1B';
COMMIT;

SELECT seat_no, holder FROM seats ORDER BY seat_no;
