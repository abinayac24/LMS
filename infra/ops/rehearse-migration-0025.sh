#!/usr/bin/env bash
# Rehearse migration 0025 (Centralized Course Library) on a RESTORED COPY of the live database. Never touches live.
#
#   bash infra/ops/rehearse-migration-0025.sh <db.dump>     # custom-format dump of the live database (at 0024)
#
# Exit 0 only if: the dump restores; the copy is at 0024; 0025 upgrades it without changing any existing table's row
# count; the five library tables have ENABLE + FORCE RLS; grants are exactly as designed; as the runtime role a tenant sees
# only published catalogue rows, cannot write global tables, cannot read another tenant's selections, cannot DELETE;
# licence evidence cannot be rewritten; downgrade to 0024 removes only the library tables; a second upgrade works.
# The scratch database is dropped at the end. 0025 is read from backend/alembic/proposed (the repository is not changed).
set -euo pipefail
cd "$(dirname "$0")/../.."
export MSYS_NO_PATHCONV=1
DUMP="${1:?usage: rehearse-migration-0025.sh <db.dump>}"
[ -f "$DUMP" ] || { echo "no such dump: $DUMP"; exit 90; }
SCR="lms_rehearsal25_$(date -u +%Y%m%d%H%M%S)"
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
[ "$(SQL -c 'select version_num from alembic_version')" = "0024" ] && ok "copy is at 0024" || bad "copy is not at 0024"
LIB="library_providers','library_courses','library_course_versions','library_licence_evidence','library_selections"
COUNTS="select string_agg(format('select %L t, count(*) c from public.%I', tablename, tablename), ' union all ' order by tablename) from pg_tables where schemaname='public' and tablename not in ('$LIB')"
snap() { SQL -c "$(SQL -c "$COUNTS") order by t"; }
BEFORE="$(snap)"; ok "row counts recorded ($(echo "$BEFORE" | wc -l) tables)"

cp -r backend/alembic "$WORK/alembic"; cp backend/alembic/proposed/0025_course_library.py "$WORK/alembic/versions/"
ALEMBIC() { docker run --rm --network "$NET" -w /srv -e ENV=development \
  -e JWT_ACCESS_SECRET=rehearsal-access-secret-min-32-chars-xxxx -e JWT_REFRESH_SECRET=rehearsal-refresh-secret-min-32-chars-xxx \
  -e DATABASE_URL="postgresql+asyncpg://lms_app:lms_app_dev_password@postgres:5432/$SCR" \
  -e MIGRATION_DATABASE_URL="postgresql+asyncpg://lms_owner:lms_owner_dev_password@postgres:5432/$SCR" \
  -e REDIS_URL=redis://redis:6379/13 -v "$(pwd -W 2>/dev/null || pwd)/backend/app:/srv/app:ro" -v "$(cd "$WORK" && pwd -W 2>/dev/null || pwd)/alembic:/srv/alembic:ro" \
  "$IMG" alembic "$@" >/dev/null 2>&1; }
ALEMBIC upgrade head
[ "$(SQL -c 'select version_num from alembic_version')" = "0025" ] && ok "upgrade 0024 -> 0025" || bad "upgrade did not reach 0025"
[ "$(snap)" = "$BEFORE" ] && ok "no existing table changed (row counts identical)" || bad "row counts changed after upgrade"
[ "$(SQL -c "select count(*) from pg_class where relname in ('$LIB') and relrowsecurity and relforcerowsecurity")" = "5" ] && ok "ENABLE + FORCE RLS on all five tables" || bad "RLS flags"
[ "$(SQL -c "select string_agg(table_name||':'||privilege_type, ',' order by table_name, privilege_type) from information_schema.role_table_grants where grantee='lms_app' and table_name in ('$LIB')")" = "library_course_versions:INSERT,library_course_versions:SELECT,library_course_versions:UPDATE,library_courses:INSERT,library_courses:SELECT,library_courses:UPDATE,library_licence_evidence:INSERT,library_licence_evidence:SELECT,library_providers:INSERT,library_providers:SELECT,library_providers:UPDATE,library_selections:INSERT,library_selections:SELECT,library_selections:UPDATE" ] && ok "lms_app grants exactly as designed (no DELETE anywhere)" || bad "grants"

read -r A B < <(SQL -c "select string_agg(id::text,' ' order by slug) from tenants")
[ -n "${B:-}" ] || bad "need two tenants in the copy for the isolation checks"
U="$(SQL -c 'select id from users limit 1')"
ADMIN="$(SQL -c "insert into platform_admins (id, email, full_name, password_hash) values (gen_random_uuid(),'rehearsal@example.invalid','Rehearsal','x') returning id" | head -1)"
P="$(SQL -c "insert into library_providers (key,name,provider_type,created_by) values ('rehearsal-prov','Rehearsal','other','$ADMIN') returning id" | head -1)"
PUB="$(SQL -c "insert into library_courses (slug,provider_id,title,status,created_by) values ('rehearsal-pub','$P','Published','published','$ADMIN') returning id" | head -1)"
DRAFT="$(SQL -c "insert into library_courses (slug,provider_id,title,status,created_by) values ('rehearsal-draft','$P','Draft','draft','$ADMIN') returning id" | head -1)"
V="$(SQL -c "insert into library_course_versions (course_id,version_label,dataset_key,package_sha256,status,published_at,created_by) values ('$PUB','1.0','rehearsal-key','$(printf 'a%.0s' $(seq 64))','published',now(),'$ADMIN') returning id" | head -1)"
APP() { docker exec -i -e PGPASSWORD=lms_app_dev_password "$PG" psql -h 127.0.0.1 -U lms_app -d "$SCR" -X -q -t -A "$@"; }
OUT="$(APP 2>&1 <<SQL
begin; select set_config('app.tenant_id','$A',true);
select 'A_SEES_COURSES=' || count(*) from library_courses where slug like 'rehearsal-%';
insert into library_selections (tenant_id, course_id, version_id, dataset_key, selected_by) values ('$A','$PUB','$V','rehearsal-key','$U');
select 'A_SEES_SEL=' || count(*) from library_selections;
savepoint s1; insert into library_selections (tenant_id, course_id, version_id, dataset_key, selected_by) values ('$B','$PUB','$V','rehearsal-key','$U'); rollback to s1;
savepoint s2; insert into library_providers (key,name,provider_type,created_by) values ('evil','Evil','other','$ADMIN'); rollback to s2;
savepoint s3; delete from library_selections; rollback to s3;
with q as (update library_courses set title='x' returning 1) select 'UPD_COURSES=' || count(*) from q;
update library_licence_evidence set rights_holder='x';
commit;
begin; select set_config('app.tenant_id','$B',true); select 'B_SEES_SEL=' || count(*) from library_selections; commit;
begin; select 'UNBOUND_SEL=' || count(*) from library_selections; commit;
SQL
)"
echo "$OUT" | grep -q "A_SEES_COURSES=1" && ok "tenant sees the published course but not the draft" || bad "course visibility"
echo "$OUT" | grep -q "A_SEES_SEL=1" && ok "same-tenant selection accepted" || bad "same-tenant selection"
[ "$(echo "$OUT" | grep -c 'row-level security')" -ge 2 ] && ok "cross-tenant selection and global-table insert refused by RLS" || bad "RLS refusals"
echo "$OUT" | grep -q "permission denied" && ok "DELETE refused for lms_app" || bad "DELETE not refused"
echo "$OUT" | grep -q "UPD_COURSES=0" && echo "$OUT" | grep -q "permission denied for table library_licence_evidence" && ok "tenant cannot update the catalogue (0 rows) or licence evidence (no UPDATE grant)" || bad "global updates"
echo "$OUT" | grep -q "B_SEES_SEL=0" && ok "other tenant sees 0 selections" || bad "other tenant sees rows"
echo "$OUT" | grep -q "UNBOUND_SEL=0" && ok "unbound session sees 0 selections" || bad "unbound sees rows"
SQL -c "insert into library_licence_evidence (course_id,licence_name,rights_holder,evidence_reference,redistribution_allowed,commercial_use_allowed,modification_allowed,recorded_by) values ('$PUB','L','R','E',true,true,true,'$ADMIN')" >/dev/null
SQL -c "update library_licence_evidence set rights_holder='x'" >/dev/null 2>&1 && bad "evidence was rewritten by the owner role" || ok "licence evidence is append-only (trigger refuses UPDATE)"

ALEMBIC downgrade 0024
[ "$(SQL -c 'select version_num from alembic_version')" = "0024" ] && [ "$(SQL -c "select count(*) from pg_class where relname in ('$LIB')")" = "0" ] && ok "downgrade removes only the library tables" || bad "downgrade"
SQL -c "delete from platform_admins where email='rehearsal@example.invalid'" >/dev/null  # the rehearsal's own scratch row
[ "$(snap)" = "$BEFORE" ] && ok "existing data unchanged after downgrade" || bad "data changed by downgrade"
ALEMBIC upgrade head
[ "$(SQL -c 'select version_num from alembic_version')" = "0025" ] && ok "re-upgrade works" || bad "re-upgrade"
echo "REHEARSAL OK: migration 0025 is safe on a copy of this database. Live was not touched."
