## Learning objectives

- take an unnormalized clinic-appointment spreadsheet and design a clean 3NF PostgreSQL 16 schema,
- eliminate insertion, update, and deletion anomalies using foreign keys and junction/detail tables,
- use a `STORED` generated column and partial unique index for active appointments.

## Design notes and edge cases

Given flat spreadsheet data containing `(patient_name, patient_phone, doctor_name, specialty, appt_date, slot_code, fee_cents, notes, cancelled_at)`, normalize it into `specialties`, `doctors`, `patients`, and `appointments`. Add a partial unique index `WHERE cancelled_at IS NULL` so a doctor cannot have two active bookings in the same `(doctor_id, appt_date, slot_code)` yet a cancelled slot can be re-booked cleanly!

## Assignment: Clinic 3NF schema refactoring

Normalize clinic booking data into `specialties`, `doctors`, `patients`, and `appointments` with a generated `taxed_fee_cents` column and partial unique slot index.

### Requirements

1. Create `specialties`, `doctors` (referencing `specialties`), `patients`, and `appointments` in 3NF.
2. Add a `STORED` generated column `total_cents` (`fee_cents + fee_cents / 10`) on `appointments`.
3. Create a partial unique index on `appointments (doctor_id, appt_date, slot_code) WHERE cancelled_at IS NULL`.
4. Seed sample rows, cancel one appointment, and re-book the freed slot successfully.
5. Query an appointment schedule joining all 4 tables sorted by `appt_date, slot_code`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Clean 3NF table decomposition | 30 |
| STORED generated column | 20 |
| Partial unique index for re-booking cancelled slots | 25 |
| Seed & re-booking verification | 15 |
| Multi-table schedule query & ORDER BY | 10 |

### Hints

- Use `cancelled_at timestamptz` defaulting to `NULL` so cancelled appointments keep audit history without blocking slot reuse.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Clinic 3NF schema reference solution

```sql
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
```

Expected output:

```text
 appt_id |  doctor   |  specialty  | patient | appt_date  | slot_code | total_cents | cancelled 
---------+-----------+-------------+---------+------------+-----------+-------------+-----------
       1 | Dr. Mehta | Cardiology  | Asha    | 2026-12-15 | 09:00     |        5500 | t
       2 | Dr. Mehta | Cardiology  | Bilal   | 2026-12-15 | 09:00     |        5500 | f
       3 | Dr. Lin   | Dermatology | Asha    | 2026-12-15 | 10:00     |        4400 | f
(3 rows)
```

- Partial unique index `uq_active_doctor_slot` permits Bilal to take `09:00` after Asha's appointment is cancelled, while keeping full historical audit rows.
