CREATE TABLE events (
    event_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title    text NOT NULL,
    city     text NOT NULL DEFAULT 'Online'
);
INSERT INTO events (title, city) VALUES ('SQL Meetup', 'Pune');
INSERT INTO events (title) VALUES ('Database Webinar');
SELECT event_id, title, city FROM events ORDER BY event_id;
