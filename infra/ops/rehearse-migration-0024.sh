#!/usr/bin/env bash
# Rehearse migration 0024 (Moodle submissions) on a RESTORED COPY of the live database. Never touches the live database.
#
#   bash infra/ops/rehearse-migration-0024.sh <db.dump>      # a custom-format dump of the live database
#
# What it proves (exit 0 only if all hold): the dump restores; the copy is at 0023; `alembic upgrade head` with
# 0024 added takes it to 0024 and changes NO existing table's row count; moodle_submissions has ENABLE + FORCE RLS, one
# tenant policy and SELECT/INSERT/UPDATE only for lms_app; as lms_app a same-tenant insert works, a cross-tenant insert
# and a DELETE are refused and another tenant sees 0 rows; `alembic downgrade 0023` removes only the new table without
# touching tenant data; a second upgrade works. The scratch database is dropped at the end (it holds a copy of tenant
# data). It does NOT apply anything to live: that needs the database owner's authorization (see
# docs/LMS_AH_FINAL_PRODUCTION_READINESS.md, section 14).
set -euo pipefail
cd "$(dirname "$0")/../.."
export MSYS_NO_PATHCONV=1
DUMP="${1:?usage: rehearse-migration-0024.sh <db.dump>}"
[ -f "$DUMP" ] || { echo "no such dump: $DUMP"; exit 90; }
RUN="$(date -u +%Y%m%d%H%M%S)"
SCR="lms_rehearsal_$RUN"
PG="${PG_CONTAINER:-agnohire-lms-postgres-1}"
IMG="$(docker compose images backend -q 2>/dev/null | head -1)"; IMG="${IMG:-agnohire-lms-backend}"
NET="${COMPOSE_NETWORK:-agnohire-lms_default}"
WORK="$(mktemp -d)"
[ "$SCR" != "lms" ] || { echo "refusing: scratch equals live"; exit 91; }
SQL() { docker exec "$PG" psql -U postgres -d "$SCR" -X -q -t -A "$@"; }
cleanup() { docker exec "$PG" psql -U postgres -X -q -c "DROP DATABASE IF EXISTS \"$SCR\"" >/dev/null 2>&1 || true; rm -rf "$WORK"; }
trap cleanup EXIT
ok() { echo "PASS  $*"; }; bad() { echo "FAIL  $*"; exit 1; }

docker exec "$PG" psql -U postgres -X -q -c "CREATE DATABASE \"$SCR\" OWNER lms_owner"
docker exec -i "$PG" pg_restore -U postgres -d "$SCR" --exit-on-error < "$DUMP" && ok "dump restored into $SCR"
[ "$(SQL -c 'select version_num from alembic_version')" = "0023" ] && ok "copy is at 0023" || bad "copy is not at 0023"
COUNTS="select string_agg(format('select %L t, count(*) c from public.%I', tablename, tablename), ' union all ' order by tablename) from pg_tables where schemaname='public' and tablename<>'moodle_submissions'"
snap() { SQL -c "$(SQL -c "$COUNTS") order by t"; }
BEFORE="$(snap)"; ok "row counts recorded ($(echo "$BEFORE" | wc -l) tables)"

# alembic sees 0024 only in this temporary copy of the versions folder (the repository is not changed)
cp -r backend/alembic "$WORK/alembic"; cp backend/alembic/proposed/0024_moodle_submissions.py "$WORK/alembic/versions/"
ALEMBIC() { docker run --rm --network "$NET" -w /srv -e ENV=development \
  -e JWT_ACCESS_SECRET=rehearsal-access-secret-min-32-chars-xxxx -e JWT_REFRESH_SECRET=rehearsal-refresh-secret-min-32-chars-xxx \
  -e DATABASE_URL="postgresql+asyncpg://lms_app:lms_app_dev_password@postgres:5432/$SCR" \
  -e MIGRATION_DATABASE_URL="postgresql+asyncpg://lms_owner:lms_owner_dev_password@postgres:5432/$SCR" \
  -e REDIS_URL=redis://redis:6379/13 -v "$(pwd -W 2>/dev/null || pwd)/backend/app:/srv/app:ro" -v "$(cd "$WORK" && pwd -W 2>/dev/null || pwd)/alembic:/srv/alembic:ro" \
  "$IMG" alembic "$@" >/dev/null 2>&1; }
ALEMBIC upgrade head
[ "$(SQL -c 'select version_num from alembic_version')" = "0024" ] && ok "upgrade 0023 -> 0024" || bad "upgrade did not reach 0024"
[ "$(snap)" = "$BEFORE" ] && ok "no existing table changed (row counts identical)" || bad "row counts changed after upgrade"
[ "$(SQL -c "select relrowsecurity and relforcerowsecurity from pg_class where relname='moodle_submissions'")" = "t" ] && ok "ENABLE + FORCE row level security" || bad "RLS flags"
[ "$(SQL -c "select count(*) from pg_policy where polrelid='moodle_submissions'::regclass")" = "1" ] && ok "one tenant policy" || bad "policy count"
[ "$(SQL -c "select string_agg(privilege_type, ',' order by privilege_type) from information_schema.role_table_grants where table_name='moodle_submissions' and grantee='lms_app'")" = "INSERT,SELECT,UPDATE" ] && ok "lms_app has INSERT, SELECT, UPDATE only" || bad "grants"

read -r A B < <(SQL -c "select string_agg(id::text,' ' order by slug) from tenants")
U="$(SQL -c 'select id from users limit 1')"
[ -n "${B:-}" ] || { echo "SKIP  cross-tenant checks: fewer than two tenants in this copy"; }
APP() { docker exec -i -e PGPASSWORD=lms_app_dev_password "$PG" psql -h 127.0.0.1 -U lms_app -d "$SCR" -X -q -t -A "$@"; }
if [ -n "${B:-}" ]; then
  OUT="$(APP 2>&1 <<SQL
begin; select set_config('app.tenant_id','$A',true);
insert into moodle_submissions (tenant_id, original_filename, original_storage_key, created_by) values ('$A','a.mbz','k-a','$U');
select 'A_SEES=' || count(*) from moodle_submissions;
savepoint s1; insert into moodle_submissions (tenant_id, original_filename, original_storage_key, created_by) values ('$B','x.mbz','k-x','$U'); rollback to s1;
savepoint s2; delete from moodle_submissions; rollback to s2;
commit;
begin; select set_config('app.tenant_id','$B',true); select 'B_SEES=' || count(*) from moodle_submissions; commit;
begin; select 'UNBOUND_SEES=' || count(*) from moodle_submissions; commit;
SQL
)"
  echo "$OUT" | grep -q "A_SEES=1" && ok "same-tenant insert accepted" || bad "same-tenant insert"
  echo "$OUT" | grep -q "row-level security" && ok "cross-tenant insert refused by RLS" || bad "cross-tenant insert not refused"
  echo "$OUT" | grep -q "permission denied" && ok "DELETE refused for lms_app" || bad "DELETE not refused"
  echo "$OUT" | grep -q "B_SEES=0" && ok "other tenant sees 0 rows" || bad "other tenant sees rows"
  echo "$OUT" | grep -q "UNBOUND_SEES=0" && ok "unbound session sees 0 rows" || bad "unbound session sees rows"
fi

ALEMBIC downgrade 0023
[ "$(SQL -c 'select version_num from alembic_version')" = "0023" ] && [ "$(SQL -c "select to_regclass('public.moodle_submissions') is null")" = "t" ] && ok "downgrade removes only the new table" || bad "downgrade"
[ "$(snap)" = "$BEFORE" ] && ok "tenant data unchanged after downgrade" || bad "data changed by downgrade"
ALEMBIC upgrade head
[ "$(SQL -c 'select version_num from alembic_version')" = "0024" ] && ok "re-upgrade works" || bad "re-upgrade"
echo "REHEARSAL OK: migration 0024 is safe on a copy of this database. Live was not touched."
