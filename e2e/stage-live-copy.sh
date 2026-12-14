#!/bin/bash
# ISOLATED STAGING from a copy of the live database (throwaway database lms_browser, Redis db 14, ports 8100 / 5183).
# Restores a custom-format dump of the live database, applies migration 0024 TO THE COPY ONLY, seeds one throwaway
# platform reviewer (rig account) and starts the rig backend, worker and a Vite server for the tenant slug in STAGE_SLUG.
# The live database is only ever read by the dump you pass in. Usage: SCRATCH=<dir> bash e2e/stage-live-copy.sh <db.dump>
set -u
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")" || exit 1
. rig/rig-env.sh
DUMP="${1:?usage: stage-live-copy.sh <db.dump>}"; [ -f "$DUMP" ] || { echo "no dump"; exit 2; }
SLUG="${STAGE_SLUG:-demo}"
docker rm -f lmsbr-backend lmsbr-worker lmsbr-vite-demo >/dev/null 2>&1
rm -rf "$SP/browser-datasets"/*; cp -r ../datasets/python-fundamentals "$SP/browser-datasets/"; cp -r ../datasets/courses "$SP/browser-datasets/"
docker exec agnohire-lms-postgres-1 psql -U postgres -d lms_browser -q \
  -c "DROP SCHEMA public CASCADE" -c "CREATE SCHEMA public" -c "GRANT ALL ON SCHEMA public TO lms_owner" -c "GRANT USAGE ON SCHEMA public TO lms_app" >/dev/null 2>&1
docker exec agnohire-lms-redis-1 redis-cli -n 14 FLUSHDB >/dev/null
docker exec -i agnohire-lms-postgres-1 pg_restore -U postgres -d lms_browser --exit-on-error < "$DUMP" || { echo "RESTORE FAILED"; exit 3; }
echo "restored: revision $(docker exec agnohire-lms-postgres-1 psql -U postgres -d lms_browser -At -c 'select version_num from alembic_version')"
docker run --rm "${RIG[@]}" -w /srv agnohire-lms-backend sh -c "python /srv/rig/apply_0024.py >/dev/null; python -m app.scripts.sync_system_roles >/dev/null"
echo "after 0024 (copy): revision table moodle_submissions=$(docker exec agnohire-lms-postgres-1 psql -U postgres -d lms_browser -At -c "select to_regclass('public.moodle_submissions') is not null")"
docker run -d --name lmsbr-backend --label com.agnohire.lms-browser=1 -p 127.0.0.1:8100:8000 "${RIG[@]}" -w /srv agnohire-lms-backend uvicorn app.main:app --host 0.0.0.0 --port 8000 >/dev/null
docker run -d --name lmsbr-worker --label com.agnohire.lms-browser=1 "${RIG[@]}" -w /srv agnohire-lms-backend arq app.workers.settings.WorkerSettings >/dev/null
for i in $(seq 1 40); do curl -s -m 3 -H "X-Tenant-Slug: $SLUG" http://127.0.0.1:8100/api/v1/health | grep -q ok && break; sleep 2; done
docker run --rm "${RIG[@]}" -w /srv -e PYTHONPATH=/srv agnohire-lms-backend python /srv/rig/seed_platform_reviewer.py | tail -1
docker run -d --name lmsbr-vite-demo --label com.agnohire.lms-browser=1 --network agnohire-lms_default -p 127.0.0.1:5183:5183 \
  -e VITE_DEV_PROXY_TARGET=http://lmsbr-backend:8000 -e VITE_ALLOWED_HOSTS=localhost,127.0.0.1 -e VITE_API_URL=/api/v1 -e VITE_DEV_TENANT_SLUG="$SLUG" \
  -v "$(cd .. && pwd -W)/frontend/index.html:/app/index.html" -v "$(cd .. && pwd -W)/frontend/src:/app/src" -v "$(cd .. && pwd -W)/frontend/vite.config.ts:/app/vite.config.ts" \
  agnohire-lms-frontend pnpm dev --host 0.0.0.0 --port 5183 >/dev/null
for i in $(seq 1 40); do curl -s -m 3 -o /dev/null -w "%{http_code}" http://127.0.0.1:5183/ | grep -q 200 && break; sleep 2; done
echo STAGING-READY
