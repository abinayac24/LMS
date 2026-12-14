#!/bin/sh
# Idempotent database-role bootstrap (ADR-0016). Run ONCE per cluster by the superuser:
#   - docker compose: mounted into /docker-entrypoint-initdb.d (first start of a fresh volume)
#   - CI / manual:    POSTGRES_USER=... POSTGRES_DB=... PGHOST=... PGPASSWORD=... sh bootstrap_roles.sh
#
# Creates four LOGIN roles, none superuser and none BYPASSRLS:
#   agnohire_migrator  owns all objects, runs Alembic (DDL). Never used by the running app.
#   agnohire_app       DML only, subject to RLS. The only role tenant requests may use.
#   agnohire_platform  provisioning/metadata path; explicit policies, no BYPASSRLS.
#   agnohire_auth      unauthenticated auth paths (login, refresh, invitation accept); every
#                      policy is bound to one transaction-local key, so it cannot scan (ADR-0023).
# Migrations only GRANT to these roles; they never create them.
set -eu

: "${POSTGRES_USER:?POSTGRES_USER (superuser) is required}"
: "${AGNOHIRE_DB_MIGRATOR_PASSWORD:?AGNOHIRE_DB_MIGRATOR_PASSWORD is required}"
: "${AGNOHIRE_DB_APP_PASSWORD:?AGNOHIRE_DB_APP_PASSWORD is required}"
: "${AGNOHIRE_DB_PLATFORM_PASSWORD:?AGNOHIRE_DB_PLATFORM_PASSWORD is required}"
: "${AGNOHIRE_DB_AUTH_PASSWORD:?AGNOHIRE_DB_AUTH_PASSWORD is required}"
DB_NAME="${POSTGRES_DB:-$POSTGRES_USER}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$DB_NAME" \
  -v dbname="$DB_NAME" \
  -v migrator_pw="$AGNOHIRE_DB_MIGRATOR_PASSWORD" \
  -v app_pw="$AGNOHIRE_DB_APP_PASSWORD" \
  -v platform_pw="$AGNOHIRE_DB_PLATFORM_PASSWORD" \
  -v auth_pw="$AGNOHIRE_DB_AUTH_PASSWORD" <<'SQL'
-- Create missing roles.
SELECT format('CREATE ROLE %I LOGIN', r.name)
FROM (VALUES ('agnohire_migrator'), ('agnohire_app'), ('agnohire_platform'),
             ('agnohire_auth')) AS r(name)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r.name)
\gexec

-- (Re)assert attributes and rotate passwords on every run.
SELECT format(
  'ALTER ROLE %I NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD %L',
  r.name, r.pw)
FROM (VALUES ('agnohire_migrator', :'migrator_pw'),
             ('agnohire_app', :'app_pw'),
             ('agnohire_platform', :'platform_pw'),
             ('agnohire_auth', :'auth_pw')) AS r(name, pw)
\gexec

-- Database-level access: nobody but these roles (and superusers) may connect.
REVOKE ALL ON DATABASE :"dbname" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"dbname" TO agnohire_migrator, agnohire_app, agnohire_platform,
  agnohire_auth;

-- Schema-level: only the migrator may create objects.
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO agnohire_migrator;
GRANT USAGE ON SCHEMA public TO agnohire_app, agnohire_platform, agnohire_auth;
SQL

echo "agnohire role bootstrap complete for database ${DB_NAME}"
