CREATE TABLE members (
    member_id integer PRIMARY KEY,
    name      text NOT NULL
);

CREATE TABLE gym_classes (
    class_id integer PRIMARY KEY,
    name     text NOT NULL
);

CREATE TABLE bookings (
    member_id integer REFERENCES members (member_id),
    class_id  integer REFERENCES gym_classes (class_id),
    PRIMARY KEY (member_id, class_id)
);

INSERT INTO members VALUES (1, 'Leila'), (2, 'Tom');
INSERT INTO gym_classes VALUES (10, 'Spin'), (20, 'Yoga');
INSERT INTO bookings VALUES (1, 10), (1, 20), (2, 20);

SELECT m.name AS member, c.name AS class
FROM bookings b
JOIN members m     ON m.member_id = b.member_id
JOIN gym_classes c ON c.class_id = b.class_id
ORDER BY m.name, c.name;
