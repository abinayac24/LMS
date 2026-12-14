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
