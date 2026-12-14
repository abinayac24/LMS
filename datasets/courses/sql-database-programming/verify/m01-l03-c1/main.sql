-- server_version_num is e.g. 160004 for 16.4; dividing by 10000 keeps the major version.
SELECT current_setting('server_version_num')::integer / 10000 AS major_version;

-- The database encoding should be UTF8 so any language's text can be stored.
SELECT pg_encoding_to_char(encoding) AS encoding
FROM pg_database
WHERE datname = current_database();
