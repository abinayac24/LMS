#!/bin/sh
# Runs once, right after 01-roles.sql, on first initialisation of an EMPTY data directory.
# 01-roles.sql creates the roles with DEVELOPMENT passwords. When LMS_OWNER_PASSWORD / LMS_APP_PASSWORD are passed to
# the postgres container (docker-compose.prod.yml does), the real passwords replace them here. Without the variables
# (development compose) this is a no-op. Values are passed as psql variables and never echoed.
set -eu
for pair in "lms_owner:LMS_OWNER_PASSWORD" "lms_app:LMS_APP_PASSWORD"; do
  role="${pair%%:*}"; var="${pair##*:}"; eval "val=\${$var:-}"
  [ -n "$val" ] || continue
  psql -v ON_ERROR_STOP=1 -q --username "$POSTGRES_USER" --dbname postgres -v role="$role" -v pw="$val" <<'SQL'
ALTER ROLE :"role" PASSWORD :'pw';
SQL
done
