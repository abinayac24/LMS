CREATE TABLE specialties (
    specialty_id integer PRIMARY KEY,
    name         text NOT NULL UNIQUE
);

CREATE TABLE doctors (
    doctor_id    integer PRIMARY KEY,
    name         text    NOT NULL,
    specialty_id integer NOT NULL REFERENCES specialties (specialty_id)
);

CREATE TABLE patients (
    patient_id integer PRIMARY KEY,
    name       text NOT NULL,
    phone      text NOT NULL UNIQUE
);

CREATE TABLE appointments (
    appt_id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    doctor_id    integer NOT NULL REFERENCES doctors (doctor_id),
    patient_id   integer NOT NULL REFERENCES patients (patient_id),
    appt_date    date    NOT NULL,
    slot_code    text    NOT NULL,
    fee_cents    integer NOT NULL CHECK (fee_cents > 0),
    total_cents  integer GENERATED ALWAYS AS (fee_cents + fee_cents / 10) STORED,
    cancelled_at timestamptz
);

CREATE UNIQUE INDEX uq_active_doctor_slot
ON appointments (doctor_id, appt_date, slot_code)
WHERE cancelled_at IS NULL;

INSERT INTO specialties VALUES (1, 'Cardiology'), (2, 'Dermatology');
INSERT INTO doctors VALUES (10, 'Dr. Mehta', 1), (11, 'Dr. Lin', 2);
INSERT INTO patients VALUES (100, 'Asha', '555-0101'), (101, 'Bilal', '555-0102');

INSERT INTO appointments (doctor_id, patient_id, appt_date, slot_code, fee_cents)
VALUES (10, 100, DATE '2026-12-15', '09:00', 5000);

-- Cancel Asha's slot and re-book the exact same doctor/date/slot for Bilal
UPDATE appointments SET cancelled_at = now() WHERE appt_id = 1;

INSERT INTO appointments (doctor_id, patient_id, appt_date, slot_code, fee_cents)
VALUES (10, 101, DATE '2026-12-15', '09:00', 5000),
       (11, 100, DATE '2026-12-15', '10:00', 4000);

SELECT a.appt_id, d.name AS doctor, sp.name AS specialty, p.name AS patient,
       a.appt_date, a.slot_code, a.total_cents,
       (a.cancelled_at IS NOT NULL) AS cancelled
FROM appointments a
JOIN doctors d ON d.doctor_id = a.doctor_id
JOIN specialties sp ON sp.specialty_id = d.specialty_id
JOIN patients p ON p.patient_id = a.patient_id
ORDER BY a.appt_date, a.slot_code, a.appt_id;
