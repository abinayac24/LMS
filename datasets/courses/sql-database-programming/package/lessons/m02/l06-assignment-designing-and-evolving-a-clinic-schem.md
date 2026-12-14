## Learning objectives

- Create a schema with tables, identity keys and defaults, then evolve it with ALTER TABLE.
- Migrate string columns safely to strongly typed columns using `ALTER COLUMN ... TYPE ... USING`.
- Verify resulting table metadata directly against `information_schema.columns`.

## Before you begin

Always write schema migrations as clean, repeatable scripts starting from an empty database so every `CREATE SCHEMA`, `CREATE TABLE`, and `ALTER TABLE` step executes sequentially without manual setup. Qualify every table reference with `clinic.` (or set `search_path`) and order the final patient query deterministically by `p.name`.

## Assignment: Clinic schema, version 1 and version 2

A small clinic needs a database for doctors and patients. Write one script that builds version 1 of the schema, loads sample data, then applies a 'version 2' migration and proves the result.

### Requirements

1. Create a schema `clinic` and put every table in it.
2. Version 1: `doctors` (identity key, name, specialty defaulting to 'General Practice') and `patients` (identity key, full name, date of birth stored as text for now, doctor reference).
3. Insert two doctors and three patients.
4. Version 2 migration: convert date of birth to the `date` type, add `phone text`, rename `full_name` to `name`, and add `registered boolean NOT NULL DEFAULT true`.
5. List patients with their doctor's name and specialty, sorted by patient name.
6. Query `information_schema.columns` to show the final structure of `clinic.patients`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Schema and version 1 tables with correct keys and defaults | 25 |
| Sample data loads in an empty database | 15 |
| Version 2 migration correct, including the type conversion | 30 |
| Report joins patients and doctors with deterministic order | 20 |
| Readable formatting and comments | 10 |

### Hints

- Text dates in ISO format (`'2001-07-15'`) convert with `USING date_of_birth::date`.
- Remember to qualify names with `clinic.` or set the search path.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Reference solution: clinic schema migration

```sql
-- Version 1
CREATE SCHEMA clinic;

CREATE TABLE clinic.doctors (
    doctor_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name      text NOT NULL,
    specialty text NOT NULL DEFAULT 'General Practice'
);

CREATE TABLE clinic.patients (
    patient_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name     text NOT NULL,
    date_of_birth text,
    doctor_id     integer REFERENCES clinic.doctors (doctor_id)
);

INSERT INTO clinic.doctors (name) VALUES ('Dr. Mensah');
INSERT INTO clinic.doctors (name, specialty) VALUES ('Dr. Iyer', 'Paediatrics');

INSERT INTO clinic.patients (full_name, date_of_birth, doctor_id) VALUES
    ('Rosa Lima',    '1990-02-11', 1),
    ('Kofi Boateng', '2015-09-30', 2),
    ('Anna Novak',   '1978-12-05', 1);

-- Version 2 migration
ALTER TABLE clinic.patients ALTER COLUMN date_of_birth TYPE date USING date_of_birth::date;
ALTER TABLE clinic.patients ADD COLUMN phone text;
ALTER TABLE clinic.patients RENAME COLUMN full_name TO name;
ALTER TABLE clinic.patients ADD COLUMN registered boolean NOT NULL DEFAULT true;

-- Report
SELECT p.name AS patient, p.date_of_birth, d.name AS doctor, d.specialty
FROM clinic.patients p
JOIN clinic.doctors d ON d.doctor_id = p.doctor_id
ORDER BY p.name;

-- Final structure
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = 'clinic' AND table_name = 'patients'
ORDER BY ordinal_position;
```

Expected output:

```text
   patient    | date_of_birth |   doctor   |    specialty     
--------------+---------------+------------+------------------
 Anna Novak   | 1978-12-05    | Dr. Mensah | General Practice
 Kofi Boateng | 2015-09-30    | Dr. Iyer   | Paediatrics
 Rosa Lima    | 1990-02-11    | Dr. Mensah | General Practice
(3 rows)

  column_name  | data_type | is_nullable 
---------------+-----------+-------------
 patient_id    | integer   | NO
 name          | text      | NO
 date_of_birth | date      | YES
 doctor_id     | integer   | YES
 phone         | text      | YES
 registered    | boolean   | NO
(6 rows)
```

Dates print in ISO format (`YYYY-MM-DD`), the PostgreSQL default `DateStyle`.
