CREATE TABLE events (
    event_id integer PRIMARY KEY,
    email    text NOT NULL,
    day      date NOT NULL,
    tags     text[] NOT NULL
);

INSERT INTO events
SELECT g, 'User' || g || '@Example.COM', DATE '2026-01-01' + (g % 30),
       CASE WHEN g % 10 = 0 THEN ARRAY['urgent', 'billing'] ELSE ARRAY['info'] END
FROM generate_series(1, 5000) AS g;

CREATE INDEX idx_events_email_lower ON events (lower(email));
CREATE INDEX idx_events_tags_gin ON events USING gin (tags);
ANALYZE events;

-- Query planner uses expression index and GIN index
SELECT event_id, email FROM events WHERE lower(email) = 'user42@example.com';
SELECT COUNT(*) AS urgent_count FROM events WHERE tags @> ARRAY['urgent'];
