CREATE TABLE users (
    user_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email      text NOT NULL,
    prefs      jsonb NOT NULL DEFAULT '{}'::jsonb,
    deleted_at timestamptz
);

-- Allow re-registering an email once the previous row was soft-deleted
CREATE UNIQUE INDEX uq_users_active_email ON users (email) WHERE deleted_at IS NULL;

CREATE TABLE invoice_lines (
    line_id    integer PRIMARY KEY,
    qty        integer NOT NULL CHECK (qty > 0),
    unit_cents integer NOT NULL CHECK (unit_cents > 0),
    line_cents integer GENERATED ALWAYS AS (qty * unit_cents) STORED
);

INSERT INTO users (email, prefs) VALUES ('asha@app.test', '{"theme": "dark"}');
UPDATE users SET deleted_at = now() WHERE email = 'asha@app.test';
INSERT INTO users (email, prefs) VALUES ('asha@app.test', '{"theme": "light"}'); -- succeeds!

INSERT INTO invoice_lines (line_id, qty, unit_cents) VALUES (1, 3, 1500), (2, 2, 4200);

SELECT user_id, email, prefs->>'theme' AS theme, deleted_at IS NOT NULL AS is_deleted
FROM users ORDER BY user_id;
SELECT line_id, qty, unit_cents, line_cents FROM invoice_lines ORDER BY line_id;
