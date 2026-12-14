#!/usr/bin/env bash
# Backup + scratch-restore rehearsal for the compose Postgres and the lms_files volume.
#
#   bash infra/ops/backup-restore-rehearsal.sh [OUT_DIR]
#
# SAFE BY CONSTRUCTION: the source is only READ (pg_dump, tar of the volume mounted read-only). The restore target is a
# NEW database "lms_scratch_<runid>" and a NEW volume "lms-scratch-files-<runid>"; the script refuses to run if the target
# name equals the source name, and removes only the two things it created. It never touches the live database or volume.
# Exit 0 = backup written, SHA-256 recorded, restore succeeded, schema/row counts/alembic revision/file hashes match.
# This proves the procedure on THIS host only; a production restore must be rehearsed the same way on the production host.
set -euo pipefail
cd "$(dirname "$0")/../.."
export MSYS_NO_PATHCONV=1
RUN="$(date -u +%Y%m%d%H%M%S)"
OUT="${1:-./_backup-rehearsal-$RUN}"
SRC_DB="${SRC_DB:-lms}"; SCR_DB="lms_scratch_$RUN"; SCR_VOL="lms-scratch-files-$RUN"
LIVE_VOL="$(docker volume ls -q | grep -E '(^|_)lms_files$' | head -1)"
IMG="$(docker compose images backend -q 2>/dev/null | head -1)"; IMG="${IMG:-agnohire-lms-backend}"
[ "$SCR_DB" != "$SRC_DB" ] || { echo "refusing: scratch equals source"; exit 90; }
[ -n "$LIVE_VOL" ] || { echo "cannot find the lms_files volume"; exit 91; }
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
PSQL() { docker compose exec -T postgres psql -U postgres -X -q -t -A "$@"; }
cleanup() { docker compose exec -T postgres psql -U postgres -X -q -c "DROP DATABASE IF EXISTS \"$SCR_DB\"" >/dev/null 2>&1 || true
            docker volume rm "$SCR_VOL" >/dev/null 2>&1 || true; }
trap cleanup EXIT
echo "== 1 backup: database ($SRC_DB) and files ($LIVE_VOL)"
docker compose exec -T postgres pg_dump -U postgres -Fc "$SRC_DB" > "$OUT/db.dump"
docker run --rm -v "$LIVE_VOL":/src:ro -v "$OUT":/out "$IMG" sh -c 'cd /src && tar -cf /out/files.tar .'
echo "$(date -u +%FT%TZ) $(docker compose exec -T postgres psql -U postgres -X -t -A -d "$SRC_DB" -c 'select version_num from alembic_version')" > "$OUT/alembic.txt"
( cd "$OUT" && sha256sum db.dump files.tar alembic.txt > SHA256SUMS && cat SHA256SUMS )
echo "== 2 integrity: dump is readable and verifiable"
( cd "$OUT" && sha256sum -c SHA256SUMS )
docker compose exec -T postgres pg_restore -l < "$OUT/db.dump" | wc -l | sed 's/^/dump TOC entries: /'
echo "== 3 restore into scratch database $SCR_DB and scratch volume $SCR_VOL"
PSQL -c "CREATE DATABASE \"$SCR_DB\""
docker compose exec -T postgres pg_restore -U postgres -d "$SCR_DB" --exit-on-error < "$OUT/db.dump"
docker volume create "$SCR_VOL" >/dev/null
docker run --rm -v "$SCR_VOL":/dst -v "$OUT":/out:ro "$IMG" sh -c 'cd /dst && tar -xf /out/files.tar'
echo "== 4 verify: revision, per-table row counts, policies/triggers, file hashes"
COUNTS='select string_agg(relname||'"'"'='"'"'||n, '"'"','"'"' order by relname) from (select c.relname, (xpath('"'"'/row/c/text()'"'"', query_to_xml(format('"'"'select count(*) as c from %I.%I'"'"', n.nspname, c.relname), false, true, '"'"''"'"')))[1]::text::bigint n from pg_class c join pg_namespace n on n.oid=c.relnamespace where c.relkind='"'"'r'"'"' and n.nspname='"'"'public'"'"') t'
STRUCT='select (select count(*) from pg_policies)||'"'"'/'"'"'||(select count(*) from pg_trigger where not tgisinternal)||'"'"'/'"'"'||(select count(*) from pg_indexes where schemaname='"'"'public'"'"')'
a="$(PSQL -d "$SRC_DB" -c "$COUNTS")"; b="$(PSQL -d "$SCR_DB" -c "$COUNTS")"
sa="$(PSQL -d "$SRC_DB" -c "$STRUCT")"; sb="$(PSQL -d "$SCR_DB" -c "$STRUCT")"
ra="$(PSQL -d "$SRC_DB" -c 'select version_num from alembic_version')"; rb="$(PSQL -d "$SCR_DB" -c 'select version_num from alembic_version')"
fa="$(docker run --rm -v "$LIVE_VOL":/d:ro "$IMG" sh -c 'cd /d && find . -type f | sort | xargs -r sha256sum | sha256sum')"
fb="$(docker run --rm -v "$SCR_VOL":/d:ro "$IMG" sh -c 'cd /d && find . -type f | sort | xargs -r sha256sum | sha256sum')"
fail=0
chk() { if [ "$2" = "$3" ]; then echo "MATCH  $1"; else echo "DIFFER $1: [$2] vs [$3]"; fail=1; fi; }
chk "alembic revision ($ra)" "$ra" "$rb"; chk "row counts (all public tables)" "$a" "$b"
chk "policies/triggers/indexes ($sa)" "$sa" "$sb"; chk "file tree hash" "$fa" "$fb"
if [ $fail = 0 ]; then echo "REHEARSAL OK: backup restorable on this host. Artifacts in $OUT (not deleted)."; else echo "REHEARSAL FAILED"; exit 1; fi
