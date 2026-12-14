-- Prepares the LMS Postgres database to host the Super Admin `platform` schema.
-- Run ONCE per database as the superuser (idempotent). It is deliberately gentler than the
-- reference's own bootstrap: it never REVOKEs anything from PUBLIC or touches the LMS roles/objects.
--
--   psql -U postgres -d lms -v migrator_pw=... -v app_pw=... -v platform_pw=... -v auth_pw=... \
--        -f bootstrap_roles.sql
--
-- After it: the four agnohire_* roles exist, `platform` is owned by the migrator, every role's
-- search_path is `platform` only (so nothing resolves to an LMS table by accident), and the migrator
-- may reference public.tenants (one FK: customer_profiles / organization_profiles -> tenants).
SELECT format('CREATE ROLE %I LOGIN', r.name)
FROM (VALUES ('agnohire_migrator'), ('agnohire_app'), ('agnohire_platform'), ('agnohire_auth')) AS r(name)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r.name)
\gexec

SELECT format('ALTER ROLE %I NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD %L',
              r.name, r.pw)
FROM (VALUES ('agnohire_migrator', :'migrator_pw'), ('agnohire_app', :'app_pw'),
             ('agnohire_platform', :'platform_pw'), ('agnohire_auth', :'auth_pw')) AS r(name, pw)
\gexec

SELECT format('GRANT CONNECT ON DATABASE %I TO agnohire_migrator, agnohire_app, agnohire_platform, agnohire_auth',
              current_database())
\gexec

CREATE SCHEMA IF NOT EXISTS platform AUTHORIZATION agnohire_migrator;
GRANT USAGE ON SCHEMA platform TO agnohire_app, agnohire_platform, agnohire_auth;

ALTER ROLE agnohire_migrator SET search_path = platform;
ALTER ROLE agnohire_app SET search_path = platform;
ALTER ROLE agnohire_platform SET search_path = platform;
ALTER ROLE agnohire_auth SET search_path = platform;

-- Cross-schema reference: the migrator must see `public` to name it and may REFERENCE tenants(id).
GRANT USAGE ON SCHEMA public TO agnohire_migrator;
GRANT REFERENCES (id) ON public.tenants TO agnohire_migrator;
