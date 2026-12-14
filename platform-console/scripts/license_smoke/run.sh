# License Management smoke test. Needs only Docker.
# Starts a THROWAWAY Postgres (random passwords, nothing written to disk, never the real database),
# builds the `platform` schema with the real migrations (p0001..head), checks migrate up/down/up, then
# runs the REAL license code (issue, keep-on-plan-change, overrides, suspend, regenerate, export)
# against it with the LMS link faked (no network). Run:  bash scripts/license_smoke/run.sh
# (expects "ALL PASSED").
set -u
export MSYS_NO_PATHCONV=1
HERE="$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)"
SP="$HERE"
ROOT="$(cd "$HERE/../.." && pwd -W 2>/dev/null || (cd "$HERE/../.." && pwd))"
NET=scratch-lic-net; PG=scratch-lic-pg
cleanup(){ docker rm -f $PG >/dev/null 2>&1; docker network rm $NET >/dev/null 2>&1; }
trap cleanup EXIT; cleanup
S=$(openssl rand -hex 12); M=$(openssl rand -hex 12); A=$(openssl rand -hex 12); P=$(openssl rand -hex 12); U=$(openssl rand -hex 12)
docker network create $NET >/dev/null
docker run -d --name $PG --network $NET --tmpfs /var/lib/postgresql/data -e POSTGRES_USER=scratch -e POSTGRES_PASSWORD=$S -e POSTGRES_DB=scratch postgres:16 >/dev/null
for i in $(seq 1 60); do docker exec $PG pg_isready -U scratch -d scratch >/dev/null 2>&1 && break; sleep 1; done
sleep 3
docker exec $PG psql -U scratch -d scratch -v ON_ERROR_STOP=1 -qc "CREATE TABLE public.tenants (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), name text); CREATE TABLE public.institutions (id uuid PRIMARY KEY)" || exit 1
docker exec -i $PG psql -U scratch -d scratch -v ON_ERROR_STOP=1 -q -v migrator_pw=$M -v app_pw=$A -v platform_pw=$P -v auth_pw=$U < "$ROOT/backend/platform_schema/bootstrap_roles.sql" || exit 1
ENVS="-e AGNOHIRE_ENVIRONMENT=test -e AGNOHIRE_DATABASE_URL=postgresql+psycopg://agnohire_app:$A@$PG:5432/scratch -e AGNOHIRE_REDIS_URL=redis://localhost:1/0 -e AGNOHIRE_MIGRATION_DATABASE_URL=postgresql+psycopg://agnohire_migrator:$M@$PG:5432/scratch -e AGNOHIRE_PLATFORM_DATABASE_URL=postgresql+psycopg://agnohire_platform:$P@$PG:5432/scratch -e AGNOHIRE_SETTINGS_ENCRYPTION_KEY=$(python -c 'import base64,os;print(base64.urlsafe_b64encode(os.urandom(32)).decode())') -e AGNOHIRE_LICENSE_SIGNING_KEY=$(python -c 'import base64,os;print(base64.urlsafe_b64encode(os.urandom(32)).decode())') -e PYTHONPATH=/app"
run(){ docker run --rm --network $NET -v "$ROOT/backend:/app" -v "$SP:/smoke:ro" -w /app $ENVS -e SMOKE_ADMIN_DSN="host=$PG port=5432 dbname=scratch user=scratch password=$S" platform-console-backend:latest "$@"; }
echo "== migrate up"; run alembic -c platform_schema/alembic.ini upgrade head 2>&1 | tail -4 || exit 1
echo "== down one and up again"; run sh -c "alembic -c platform_schema/alembic.ini downgrade -1 && alembic -c platform_schema/alembic.ini upgrade head" 2>&1 | tail -4
echo "== version"; docker exec $PG psql -U scratch -d scratch -tAc "select version_num from platform.alembic_version"
echo "== smoke"; run python /smoke/smoke.py 2>&1 | tail -80
exit "${PIPESTATUS[0]}"  # a failing smoke must fail the script, not be hidden by `tail`
