CREATE SCHEMA app;
CREATE SCHEMA audit;
CREATE TABLE app.log   (id integer, message text);
CREATE TABLE audit.log (id integer, message text);
INSERT INTO app.log   VALUES (1, 'user signed in');
INSERT INTO audit.log VALUES (1, 'password changed');

SET search_path = app, public;
SELECT message FROM log;

SET search_path = audit, public;
SELECT message FROM log;
