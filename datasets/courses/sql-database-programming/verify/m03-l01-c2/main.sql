SELECT '10' < '9'               AS text_compare,
       10 < 9                   AS number_compare,
       length('héllo')          AS characters,
       octet_length('héllo')    AS bytes,
       'ab'::char(4) || '|'     AS char_padding,
       true AND NULL            AS and_null,
       true OR NULL             AS or_null;

CREATE TABLE flags (name text, enabled boolean);
INSERT INTO flags VALUES ('dark_mode', 'yes'), ('beta', 'off'), ('legacy', NULL);
SELECT name, enabled FROM flags WHERE enabled ORDER BY name;
SELECT name FROM flags WHERE enabled IS NOT TRUE ORDER BY name;
