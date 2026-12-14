## Learning objectives

- Practise running scripts and reading output and errors.
- Translate simple real-world descriptions into tables, keys and relationships.

Work in a fresh database for each exercise (`dropdb --if-exists`, `createdb`), as described in the previous
lesson. Try every exercise before reading the solution.

## Beginner

**Exercise 1: expressions.** Write one `SELECT` that returns three columns: your name in upper case
(`upper`), the length of your name (`length('...')`), and `17 % 5` (the remainder). Name the columns
`name_upper`, `name_length` and `remainder`.

**Exercise 2: vocabulary.** For a table `books(isbn, title, author, published_year)`: name a natural key,
suggest a surrogate key, and say which columns a borrowing system would need in a second table
`loans` to link a loan to a book.

## Intermediate

**Exercise 3: model relationships.** For each pair, say whether the relationship is one-to-one,
one-to-many or many-to-many, and where the foreign key goes:
(a) country and capital city, (b) customer and order, (c) actor and film, (d) order and invoice
(each order produces at most one invoice).

**Exercise 4: a small catalogue.** Create a table `products(sku, name, price)` with three products of your
choice and list them sorted by price, highest first (`ORDER BY price DESC`).

## Advanced

**Exercise 5: the many-to-many design.** A gym has members and classes; a member can book many classes and a
class has many members. Write the three `CREATE TABLE` statements with primary and foreign keys, insert two
members, two classes and three bookings, and list member name and class name sorted by member then class.

## Debugging exercise

The script below should list the two courses but fails. Find **three** problems before running it.

```sql
CREATE TABLE courses (code text, title text)
INSERT INTO courses VALUES ('DB101', "Databases"), ('PH110', 'Mechanics');
SELECT * FROM course ORDER BY code;
```

## Real-world scenario

A dentist's practice keeps appointments in a spreadsheet with the columns *Patient name, Patient phone,
Dentist name, Date, Time, Treatment*. Patients phone in to change their number, and the receptionist must
update it in every row. Explain which DBMS features from this module solve the problems they have, and
sketch which tables you would create.

## Solutions

Exercise 1 and Exercise 4 are scripts; their solutions are runnable examples below. The rest:

- **Exercise 2**: natural key `isbn`; surrogate key `book_id integer`; `loans` needs `book_id` (foreign key
  to `books`), plus who borrowed it and when.
- **Exercise 3**: (a) one-to-one, foreign key `capital_city_id` in `countries` with `UNIQUE`;
  (b) one-to-many, `orders.customer_id`; (c) many-to-many, junction table `film_actors(film_id, actor_id)`;
  (d) one-to-one, `invoices.order_id` with `UNIQUE`.
- **Exercise 5**: see the runnable solution below.
- **Debugging**: (1) the `CREATE TABLE` is missing its semicolon, so `INSERT` becomes part of it;
  (2) `"Databases"` uses double quotes, which means a column name; use `'Databases'`; (3) the table is
  `courses`, not `course`.
- **Scenario**: duplicated phone numbers cause update anomalies; store patients once in `patients` (with a
  surrogate key and the phone), dentists in `dentists`, and `appointments(patient_id, dentist_id,
  starts_at, treatment)` with foreign keys. Changing a phone number then means updating one row. Constraints
  stop impossible values, and concurrency control lets two receptionists book at once safely.

#### Example: Solution: expressions

```sql
SELECT upper('Maya Lin')   AS name_upper,
       length('Maya Lin')  AS name_length,
       17 % 5              AS remainder;
```

Expected output:

```text
 name_upper | name_length | remainder 
------------+-------------+-----------
 MAYA LIN   |           8 |         2
(1 row)
```

`length` counts characters including the space, so `Maya Lin` has 8. `%` is the remainder operator.

#### Example: Solution: product catalogue sorted by price

```sql
CREATE TABLE products (sku text, name text, price numeric(8,2));

INSERT INTO products VALUES
    ('KB-01', 'Keyboard', 49.90),
    ('MS-02', 'Mouse',    19.50),
    ('MN-03', 'Monitor', 189.00);

SELECT sku, name, price
FROM products
ORDER BY price DESC;
```

Expected output:

```text
  sku  |   name   | price  
-------+----------+--------
 MN-03 | Monitor  | 189.00
 KB-01 | Keyboard |  49.90
 MS-02 | Mouse    |  19.50
(3 rows)
```

`numeric(8,2)` stores exact money values with two decimals (module 3). `DESC` sorts descending.

#### Example: Solution: gym bookings

```sql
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
```

Expected output:

```text
 member | class 
--------+-------
 Leila  | Spin
 Leila  | Yoga
 Tom    | Yoga
(3 rows)
```

The junction table `bookings` holds one row per member/class pair; its composite primary key prevents double booking.
